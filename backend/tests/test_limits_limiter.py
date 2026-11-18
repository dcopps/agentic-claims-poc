"""
The usage limiter (Prompt 34): three counters charged together, the refusal
each gives, giving back, the restart, the clean-up, failing closed, and a log
line that says nothing about who the caller is.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from pydantic import SecretStr

from backend.app.limits import (
    LimitReached,
    LimitUnavailable,
    UsageLimiter,
    caller_from_request,
    labelled_caller,
    messages,
)
from backend.app.limits.repository import UsageRepository
from backend.settings import DatabaseSettings, Settings

_NOON = datetime(2026, 11, 18, 12, 3, 20, tzinfo=UTC)
_ADDRESS = "203.0.113.7"
_ALICE = caller_from_request([], _ADDRESS, 0)
_BOB = caller_from_request([], "198.51.100.9", 0)

LimitedSettings = Callable[..., Settings]


class _Clock:
    """A clock a test moves by hand."""

    def __init__(self, now: datetime = _NOON) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def _rows(conn: psycopg.Connection) -> dict[str, int]:
    """Counts by scope (the caller scopes summed across callers)."""
    with conn.cursor() as cur:
        cur.execute("SELECT scope, SUM(count)::int FROM usage_counters GROUP BY scope")
        return {scope: total for scope, total in cur.fetchall()}


# --------------------------------------------------------------------------- #
# Charging and refusing
# --------------------------------------------------------------------------- #


def test_an_allowed_action_is_charged_to_all_three_counters(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(), clock=_Clock())
    limiter.reserve(_ALICE, "t").confirm()
    assert _rows(clean_db) == {"global": 1, "caller_day": 1, "caller": 1}


def test_the_caller_limit_refuses_with_its_sentence_and_the_window_end(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(per_caller_limit=2), clock=_Clock())
    limiter.reserve(_ALICE, "t").confirm()
    limiter.reserve(_ALICE, "t").confirm()
    with pytest.raises(LimitReached) as refused:
        limiter.reserve(_ALICE, "t")
    assert refused.value.detail == messages.CALLER_LIMIT_REACHED
    assert refused.value.status_code == 429 and refused.value.code == "limit_reached"
    # 12:03:20 sits in the 12:00–12:10 window: 400 seconds remain.
    assert refused.value.retry_after_s == 400
    # The refusal rolled its own charges back.
    assert _rows(clean_db) == {"global": 2, "caller_day": 2, "caller": 2}


def test_one_callers_limit_does_not_refuse_another(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(per_caller_limit=1), clock=_Clock())
    limiter.reserve(_ALICE, "t").confirm()
    limiter.reserve(_BOB, "t").confirm()
    with pytest.raises(LimitReached):
        limiter.reserve(_ALICE, "t")


def test_the_daily_ceiling_refuses_everyone_until_midnight_utc(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(daily_ceiling=2), clock=_Clock())
    limiter.reserve(_ALICE, "t").confirm()
    limiter.reserve(_BOB, "t").confirm()
    with pytest.raises(LimitReached) as refused:
        limiter.reserve(labelled_caller("mcp:shared-token"), "t")
    assert refused.value.detail == messages.DAILY_LIMIT_REACHED
    # 12:03:20 to 00:00 UTC.
    assert refused.value.retry_after_s == 11 * 3600 + 56 * 60 + 40


def test_the_callers_share_of_the_day_refuses_with_the_daily_sentence(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    clock = _Clock()
    limiter = UsageLimiter(
        limited_settings(per_caller_limit=2, per_caller_daily_limit=3), clock=clock
    )
    for _ in range(3):
        limiter.reserve(_ALICE, "t").confirm()
        clock.now += timedelta(minutes=10)  # a fresh short window each time
    with pytest.raises(LimitReached) as refused:
        limiter.reserve(_ALICE, "t")
    assert refused.value.detail == messages.DAILY_LIMIT_REACHED
    limiter.reserve(_BOB, "t").confirm()  # the day is not used up for anyone else


def test_the_daily_sentence_wins_when_both_limits_are_met(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(per_caller_limit=1, daily_ceiling=1), clock=_Clock())
    limiter.reserve(_ALICE, "t").confirm()
    with pytest.raises(LimitReached) as refused:
        limiter.reserve(_ALICE, "t")
    assert refused.value.detail == messages.DAILY_LIMIT_REACHED


@pytest.mark.parametrize(
    ("overrides", "sentence"),
    [
        ({"daily_ceiling": 0}, messages.DAILY_LIMIT_REACHED),
        ({"per_caller_daily_limit": 0}, messages.DAILY_LIMIT_REACHED),
        ({"per_caller_limit": 0}, messages.CALLER_LIMIT_REACHED),
    ],
)
def test_a_limit_of_zero_refuses_everything_and_counts_nothing(
    clean_db: psycopg.Connection,
    limited_settings: LimitedSettings,
    overrides: dict[str, int],
    sentence: str,
) -> None:
    limiter = UsageLimiter(limited_settings(**overrides), clock=_Clock())
    with pytest.raises(LimitReached) as refused:
        limiter.reserve(_ALICE, "t")
    assert refused.value.detail == sentence
    assert _rows(clean_db) == {}


def test_the_short_window_rolls_over(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    clock = _Clock()
    limiter = UsageLimiter(limited_settings(per_caller_limit=1), clock=clock)
    limiter.reserve(_ALICE, "t").confirm()
    clock.now = datetime(2026, 11, 18, 12, 9, 59, tzinfo=UTC)
    with pytest.raises(LimitReached):
        limiter.reserve(_ALICE, "t")
    clock.now = datetime(2026, 11, 18, 12, 10, 0, tzinfo=UTC)
    limiter.reserve(_ALICE, "t").confirm()


def test_the_day_turns_at_midnight_utc(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    clock = _Clock(datetime(2026, 11, 18, 23, 59, 59, tzinfo=UTC))
    limiter = UsageLimiter(limited_settings(daily_ceiling=1), clock=clock)
    limiter.reserve(_ALICE, "t").confirm()
    with pytest.raises(LimitReached) as refused:
        limiter.reserve(_BOB, "t")
    assert refused.value.retry_after_s == 1
    clock.now = datetime(2026, 11, 19, 0, 0, 0, tzinfo=UTC)
    limiter.reserve(_BOB, "t").confirm()


def test_many_requests_racing_a_ceiling_of_one(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(daily_ceiling=1), clock=_Clock())
    barrier = threading.Barrier(6)
    outcomes: list[str] = []

    def attempt(number: int) -> None:
        caller = caller_from_request([], f"203.0.113.{number}", 0)
        barrier.wait(timeout=10)
        try:
            limiter.reserve(caller, "t").confirm()
            outcomes.append("allowed")
        except LimitReached:
            outcomes.append("refused")

    threads = [threading.Thread(target=attempt, args=(n,)) for n in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert sorted(outcomes) == ["allowed"] + ["refused"] * 5
    assert _rows(clean_db) == {"global": 1, "caller_day": 1, "caller": 1}


# --------------------------------------------------------------------------- #
# Confirm or give back
# --------------------------------------------------------------------------- #


def test_leaving_without_confirming_gives_the_action_back(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(per_caller_limit=1), clock=_Clock())
    with pytest.raises(RuntimeError, match="some other refusal"), limiter.reserve(_ALICE, "t"):
        raise RuntimeError("some other refusal")
    assert _rows(clean_db) == {"global": 0, "caller_day": 0, "caller": 0}
    limiter.reserve(_ALICE, "t").confirm()  # the action is there to be used


def test_a_confirmed_action_stays_counted_even_if_the_work_then_fails(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(), clock=_Clock())
    with pytest.raises(RuntimeError), limiter.reserve(_ALICE, "t") as reservation:
        reservation.confirm()
        raise RuntimeError("the model call failed")
    assert _rows(clean_db)["global"] == 1


def test_an_action_is_given_back_once_only(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(), clock=_Clock())
    limiter.reserve(_BOB, "t").confirm()
    reservation = limiter.reserve(_ALICE, "t")
    reservation.release_unless_confirmed()
    reservation.release_unless_confirmed()
    assert _rows(clean_db)["global"] == 1


def test_a_failed_give_back_leaves_the_count_spent_and_does_not_raise(
    clean_db: psycopg.Connection,
    limited_settings: LimitedSettings,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    limiter = UsageLimiter(limited_settings(), clock=_Clock())
    reservation = limiter.reserve(_ALICE, "t")

    def broken(*_args: object) -> None:
        raise psycopg.OperationalError("connection to 203.0.113.7 lost")

    monkeypatch.setattr(UsageRepository, "decrement", broken)
    with caplog.at_level(logging.WARNING, logger="backend.app.limits"):
        reservation.release_unless_confirmed()
    assert _rows(clean_db)["global"] == 1
    assert "usage give-back failed: OperationalError" in caplog.text
    assert _ADDRESS not in caplog.text


# --------------------------------------------------------------------------- #
# Restart, salt, clean-up
# --------------------------------------------------------------------------- #


def test_the_limit_holds_across_a_restart(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    """A second limiter on the same database — a new process — continues the count."""
    settings = limited_settings(per_caller_limit=2)
    before = UsageLimiter(settings, clock=_Clock())
    before.reserve(_ALICE, "t").confirm()
    before.reserve(_ALICE, "t").confirm()
    after = UsageLimiter(settings, clock=_Clock())
    with pytest.raises(LimitReached):
        after.reserve(_ALICE, "t")
    after.reserve(_BOB, "t").confirm()
    assert _rows(clean_db) == {"global": 3, "caller_day": 3, "caller": 3}


def test_the_stored_key_is_a_hash_and_the_address_is_nowhere_in_the_database(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    UsageLimiter(limited_settings(), clock=_Clock()).reserve(_ALICE, "t").confirm()
    with clean_db.cursor() as cur:
        cur.execute("SELECT scope, key FROM usage_counters ORDER BY scope")
        rows = cur.fetchall()
        cur.execute("SELECT day, octet_length(salt) FROM usage_salts")
        salts = cur.fetchall()
    keys = {scope: key for scope, key in rows}
    assert keys["global"] == "all"
    assert keys["caller"] == keys["caller_day"] and len(keys["caller"]) == 64
    assert all(_ADDRESS not in key for key in keys.values())
    assert salts == [(_NOON.date(), 32)]


def test_a_labelled_caller_is_stored_under_its_label(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    limiter = UsageLimiter(limited_settings(), clock=_Clock())
    limiter.reserve(labelled_caller("mcp:shared-token"), "t").confirm()
    with clean_db.cursor() as cur:
        cur.execute("SELECT DISTINCT key FROM usage_counters WHERE scope <> 'global'")
        assert cur.fetchall() == [("mcp:shared-token",)]


def test_the_first_request_of_a_day_removes_the_days_before(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    clock = _Clock()
    settings = limited_settings()
    UsageLimiter(settings, clock=clock).reserve(_ALICE, "t").confirm()
    clock.now += timedelta(days=1)
    UsageLimiter(settings, clock=clock).reserve(_ALICE, "t").confirm()
    with clean_db.cursor() as cur:
        cur.execute("SELECT day FROM usage_salts")
        assert cur.fetchall() == [(clock.now.date(),)]
        cur.execute(
            "SELECT COUNT(*) FROM usage_counters WHERE window_start < %s", (clock.now.date(),)
        )
        assert cur.fetchone() == (0,)
    assert _rows(clean_db) == {"global": 1, "caller_day": 1, "caller": 1}


def test_start_up_clean_up_removes_earlier_days(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    clock = _Clock()
    settings = limited_settings()
    UsageLimiter(settings, clock=clock).reserve(_ALICE, "t").confirm()
    clock.now += timedelta(days=3)
    UsageLimiter(settings, clock=clock).clean_up()
    assert _rows(clean_db) == {}
    with clean_db.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM usage_salts")
        assert cur.fetchone() == (0,)


# --------------------------------------------------------------------------- #
# Failing closed, and the switch
# --------------------------------------------------------------------------- #


def _unreachable(settings: Settings) -> Settings:
    # Port 1 on the loopback refuses at once: a database that is down.
    dead = DatabaseSettings(url=SecretStr("postgresql://nobody@127.0.0.1:1/none"))
    return settings.model_copy(update={"database": dead})


def test_an_unreachable_database_refuses_the_action(
    limited_settings: LimitedSettings, caplog: pytest.LogCaptureFixture
) -> None:
    limiter = UsageLimiter(_unreachable(limited_settings()), clock=_Clock())
    with (
        caplog.at_level(logging.INFO, logger="backend.app.limits"),
        pytest.raises(LimitUnavailable) as refused,
    ):
        limiter.reserve(_ALICE, "t")
    assert refused.value.detail == messages.LIMIT_UNAVAILABLE
    assert refused.value.status_code == 503 and refused.value.code == "limit_unavailable"
    assert refused.value.retry_after_s == 60
    record = json.loads(caplog.records[-1].getMessage())
    assert record["outcome"] == "unavailable" and record["error_class"] == "OperationalError"
    assert "127.0.0.1" not in caplog.text and "nobody" not in caplog.text


def test_missing_tables_refuse_the_action(
    clean_db: psycopg.Connection,
    limited_settings: LimitedSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def missing(*_args: object) -> None:
        raise psycopg.errors.UndefinedTable('relation "usage_counters" does not exist')

    monkeypatch.setattr(UsageRepository, "increment_if_below", missing)
    with pytest.raises(LimitUnavailable):
        UsageLimiter(limited_settings(), clock=_Clock()).reserve(_ALICE, "t")


def test_start_up_clean_up_survives_an_unreachable_database(
    limited_settings: LimitedSettings, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING, logger="backend.app.limits"):
        UsageLimiter(_unreachable(limited_settings()), clock=_Clock()).clean_up()
    assert "usage clean-up failed: OperationalError" in caplog.text


def test_switched_off_touches_no_table_and_needs_no_database(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    settings = _unreachable(limited_settings(enabled=False, daily_ceiling=0))
    limiter = UsageLimiter(settings, clock=_Clock())
    limiter.clean_up()
    with limiter.reserve(_ALICE, "t") as reservation:
        reservation.confirm()
    with limiter.reserve(_ALICE, "t"):
        pass  # unconfirmed: nothing to give back
    assert _rows(clean_db) == {}


# --------------------------------------------------------------------------- #
# The log line
# --------------------------------------------------------------------------- #


def test_the_log_line_carries_counts_and_header_entries_and_no_address_or_key(
    clean_db: psycopg.Connection,
    limited_settings: LimitedSettings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    limiter = UsageLimiter(limited_settings(per_caller_limit=1), clock=_Clock())
    caller = caller_from_request(["9.9.9.9, 203.0.113.7"], "10.0.0.1", 1)
    with caplog.at_level(logging.INFO, logger="backend.app.limits"):
        limiter.reserve(caller, "pipeline.run").confirm()
        with pytest.raises(LimitReached):
            limiter.reserve(caller, "pipeline.run")
    allowed, refused = (json.loads(record.getMessage()) for record in caplog.records)
    assert allowed == {
        "event": "usage_limit",
        "route": "pipeline.run",
        "outcome": "allowed",
        "forwarded_entries": 2,
        "counts": {"global": 1, "caller_day": 1, "caller": 1},
    }
    assert refused["outcome"] == "refused_caller" and refused["forwarded_entries"] == 2
    with clean_db.cursor() as cur:
        cur.execute("SELECT key FROM usage_counters WHERE scope = 'caller'")
        (key,) = cur.fetchone() or ("",)
    for forbidden in ("203.0.113.7", "9.9.9.9", "10.0.0.1", key):
        assert forbidden and forbidden not in caplog.text
