"""
The usage counters in Postgres (Prompt 34): the atomic increment, giving back,
the daily salt and the clean-up. The race tests use two real connections
released together, so the claim "two requests cannot both pass a limit of one"
is tested against the database, not against a model of it.
"""

from __future__ import annotations

import threading
from datetime import UTC, date, datetime, timedelta

import psycopg
import pytest

from backend.app.limits.repository import UsageRepository
from backend.db.connection import open_connection
from backend.settings import Settings

_WINDOW = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)
_DAY = date(2026, 11, 18)
_RACE_ROUNDS = 15


def _count(
    conn: psycopg.Connection, scope: str, key: str, window: datetime = _WINDOW
) -> int | None:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT count FROM usage_counters WHERE scope = %s AND key = %s AND window_start = %s",
            (scope, key, window),
        )
        row = cur.fetchone()
    return None if row is None else int(row[0])


def test_the_first_action_creates_the_row(clean_db: psycopg.Connection) -> None:
    assert UsageRepository.increment_if_below(clean_db, "global", "all", _WINDOW, 3) == 1
    assert _count(clean_db, "global", "all") == 1


def test_the_limit_is_exact(clean_db: psycopg.Connection) -> None:
    results = [
        UsageRepository.increment_if_below(clean_db, "caller", "k", _WINDOW, 3) for _ in range(5)
    ]
    assert results == [1, 2, 3, None, None]
    assert _count(clean_db, "caller", "k") == 3


def test_a_refusal_changes_nothing(clean_db: psycopg.Connection) -> None:
    UsageRepository.increment_if_below(clean_db, "caller", "k", _WINDOW, 1)
    assert UsageRepository.increment_if_below(clean_db, "caller", "k", _WINDOW, 1) is None
    assert _count(clean_db, "caller", "k") == 1


def test_counters_are_separate_by_scope_key_and_window(clean_db: psycopg.Connection) -> None:
    later = _WINDOW + timedelta(minutes=10)
    assert UsageRepository.increment_if_below(clean_db, "caller", "k", _WINDOW, 1) == 1
    assert UsageRepository.increment_if_below(clean_db, "caller", "other", _WINDOW, 1) == 1
    assert UsageRepository.increment_if_below(clean_db, "caller_day", "k", _WINDOW, 1) == 1
    assert UsageRepository.increment_if_below(clean_db, "caller", "k", later, 1) == 1


def test_a_limit_below_one_is_refused_by_the_statement(clean_db: psycopg.Connection) -> None:
    with pytest.raises(ValueError, match="limit must be >= 1; found 0"):
        UsageRepository.increment_if_below(clean_db, "global", "all", _WINDOW, 0)


def test_giving_back_lowers_the_count_and_never_below_zero(clean_db: psycopg.Connection) -> None:
    UsageRepository.increment_if_below(clean_db, "caller", "k", _WINDOW, 5)
    UsageRepository.decrement(clean_db, "caller", "k", _WINDOW)
    UsageRepository.decrement(clean_db, "caller", "k", _WINDOW)
    assert _count(clean_db, "caller", "k") == 0
    # A row that does not exist is left not existing.
    UsageRepository.decrement(clean_db, "caller", "absent", _WINDOW)
    assert _count(clean_db, "caller", "absent") is None


def test_two_requests_racing_a_limit_of_one(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    """Two connections, released together, same counter, limit one: exactly one passes."""
    for round_number in range(_RACE_ROUNDS):
        key = f"race-{round_number}"
        barrier = threading.Barrier(2)
        results: list[int | None] = []

        def attempt(
            key: str = key,
            barrier: threading.Barrier = barrier,
            results: list[int | None] = results,
        ) -> None:
            with open_connection(db_settings) as conn:
                barrier.wait(timeout=10)
                results.append(UsageRepository.increment_if_below(conn, "caller", key, _WINDOW, 1))

        threads = [threading.Thread(target=attempt) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        assert sorted(results, key=lambda r: r is None) == [1, None], f"round {round_number}"
        assert _count(clean_db, "caller", key) == 1


def test_the_salt_is_created_once_and_read_after(clean_db: psycopg.Connection) -> None:
    first, created = UsageRepository.ensure_salt(clean_db, _DAY, b"a" * 32)
    second, created_again = UsageRepository.ensure_salt(clean_db, _DAY, b"b" * 32)
    assert (first, created) == (b"a" * 32, True)
    assert (second, created_again) == (b"a" * 32, False)


def test_the_salt_is_created_once_under_a_race(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    barrier = threading.Barrier(4)
    salts: list[bytes] = []
    created: list[bool] = []

    def attempt(candidate: bytes) -> None:
        with open_connection(db_settings) as conn:
            barrier.wait(timeout=10)
            salt, was_created = UsageRepository.ensure_salt(conn, _DAY, candidate)
            salts.append(salt)
            created.append(was_created)

    threads = [threading.Thread(target=attempt, args=(bytes([n]) * 32,)) for n in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)
    assert len(set(salts)) == 1 and created.count(True) == 1


def test_a_salt_of_the_wrong_length_is_refused_by_the_table(clean_db: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        UsageRepository.ensure_salt(clean_db, _DAY, b"short")


def test_clean_up_removes_earlier_days_and_leaves_today(clean_db: psycopg.Connection) -> None:
    yesterday = _DAY - timedelta(days=1)
    today_start = datetime(2026, 11, 18, tzinfo=UTC)
    UsageRepository.ensure_salt(clean_db, yesterday, b"y" * 32)
    UsageRepository.ensure_salt(clean_db, _DAY, b"t" * 32)
    UsageRepository.increment_if_below(
        clean_db, "global", "all", today_start - timedelta(days=1), 9
    )
    UsageRepository.increment_if_below(
        clean_db, "caller", "old", today_start - timedelta(minutes=5), 9
    )
    UsageRepository.increment_if_below(clean_db, "global", "all", today_start, 9)
    UsageRepository.increment_if_below(clean_db, "caller", "new", _WINDOW, 9)

    UsageRepository.delete_before(clean_db, _DAY, today_start)

    with clean_db.cursor() as cur:
        cur.execute("SELECT day FROM usage_salts")
        assert cur.fetchall() == [(_DAY,)]
        cur.execute("SELECT scope, key FROM usage_counters ORDER BY scope, key")
        assert cur.fetchall() == [("caller", "new"), ("global", "all")]
