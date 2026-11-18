"""
The usage limiter: reserve a model-calling action, then confirm it or give it back.

Three counters are charged for every action, in one transaction: the day's
total across everyone, the caller's total for the day, and the caller's total
for the current short window. If any is already at its limit the transaction
is rolled back, so a refusal changes no count, and the caller is told which
kind of limit was met.

The reservation is taken before anything else an entry point does. The entry
point then runs its own checks, and either confirms the reservation
immediately before the model-calling work or leaves without confirming, which
gives the action back: a request refused for another reason (an unknown
claim, a claim closed by a person) costs the caller nothing.

Failure is closed. If the counters cannot be read or written the action is
refused: for the test bench in particular, failing open would turn a database
fault into a period of unlimited model calls.
"""

from __future__ import annotations

import json
import logging
import math
import secrets
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from types import TracebackType

import psycopg
from starlette.concurrency import run_in_threadpool

from backend.app.limits import messages
from backend.app.limits.caller import Caller
from backend.app.limits.repository import Scope, UsageRepository, UsageStoreError
from backend.db.connection import open_connection
from backend.settings import Settings

_logger = logging.getLogger("backend.app.limits")

# The key of the one counter everyone shares.
_GLOBAL_KEY = "all"
_SALT_BYTES = 32
# What a caller is told to wait when the count could not be checked: long
# enough for a database that is waking to wake, short enough to try again.
_UNAVAILABLE_RETRY_AFTER_S = 60

# Faults that mean "the count could not be read or written" and nothing else.
_STORE_FAULTS = (psycopg.Error, OSError, UsageStoreError)

Clock = Callable[[], datetime]


class LimitRefusal(Exception):
    """A model-calling action was refused before anything was started."""

    status_code: int
    code: str

    def __init__(self, detail: str, retry_after_s: int) -> None:
        super().__init__(detail)
        self.detail = detail
        self.retry_after_s = retry_after_s


class LimitReached(LimitRefusal):
    """A limit is met: HTTP 429, MCP `limit_reached`."""

    status_code = 429
    code = messages.LIMIT_REACHED_CODE


class LimitUnavailable(LimitRefusal):
    """The count could not be checked, so the action is refused: HTTP 503."""

    status_code = 503
    code = messages.LIMIT_UNAVAILABLE_CODE


@dataclass(frozen=True)
class _Counter:
    """One counter an action is charged to, with what to say when it is full."""

    scope: Scope
    key: str
    window_start: datetime
    window_end: datetime
    limit: int
    sentence: str
    refusal_outcome: str


class _LimitMet(Exception):
    """Raised inside the charging transaction to roll it back."""

    def __init__(self, counter: _Counter) -> None:
        super().__init__(counter.scope)
        self.counter = counter


class Reservation:
    """
    One reserved action. `confirm()` keeps it; leaving without confirming
    gives it back. Usable as a context manager around an entry point's checks.
    """

    def __init__(self, give_back: Callable[[], None] | None) -> None:
        # None when the limits are switched off: there is nothing to give back.
        self._give_back = give_back
        self._confirmed = False

    def confirm(self) -> None:
        """The model-calling work is about to start: the action stays counted."""
        self._confirmed = True

    def release_unless_confirmed(self) -> None:
        if self._confirmed or self._give_back is None:
            return
        give_back, self._give_back = self._give_back, None
        give_back()

    def __enter__(self) -> Reservation:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.release_unless_confirmed()


class UsageLimiter:
    """Charges, refuses and gives back model-calling actions for one deployment."""

    def __init__(self, settings: Settings, clock: Clock | None = None) -> None:
        self._settings = settings
        self._limits = settings.rate_limit
        self._clock: Clock = clock or (lambda: datetime.now(UTC))
        # The day's salt, read from the database once per day per process. It
        # comes from the database, so every replica holds the same one.
        self._salt: tuple[date, bytes] | None = None

    def reserve(self, caller: Caller, route: str) -> Reservation:
        """
        Charge one action to `caller`, or raise `LimitRefusal`.

        Blocking (it talks to Postgres); async callers use `reserved`.
        """
        # Switched off deliberately: no count is kept and the database is not touched.
        if not self._limits.enabled:
            return Reservation(None)
        now = self._clock()
        try:
            with open_connection(self._settings) as conn:
                counters = self._counters(conn, caller, now)
                counts = self._charge(conn, counters)
        except _LimitMet as met:
            _log_decision(route, met.counter.refusal_outcome, caller)
            raise LimitReached(
                met.counter.sentence, _seconds_until(met.counter.window_end, now)
            ) from None
        except _STORE_FAULTS as exc:
            # Fail closed, and say why in the log by class only: a driver
            # message can quote a connection string.
            _log_decision(route, "unavailable", caller, error_class=type(exc).__name__)
            raise LimitUnavailable(messages.LIMIT_UNAVAILABLE, _UNAVAILABLE_RETRY_AFTER_S) from exc
        _log_decision(route, "allowed", caller, counts=counts)
        return Reservation(lambda: self._give_back(counters, route, caller))

    def clean_up(self) -> None:
        """
        Remove earlier days' salts and counters. Run at start-up; the first
        counted request of each day does the same when it creates the salt.
        """
        if not self._limits.enabled:
            return
        today = self._clock().date()
        try:
            with open_connection(self._settings) as conn:
                UsageRepository.delete_before(conn, today, _day_start(today))
        except _STORE_FAULTS as exc:
            # Housekeeping must not stop the application starting. Nothing is
            # lost: stale rows are unreachable once their day has passed, and
            # the next day's first counted request removes them.
            _logger.warning("usage clean-up failed: %s", type(exc).__name__)

    # -- internals --------------------------------------------------------- #

    def _counters(self, conn: psycopg.Connection, caller: Caller, now: datetime) -> list[_Counter]:
        """The three counters this action is charged to, most general first."""
        today = now.date()
        day_start = _day_start(today)
        day_end = day_start + timedelta(days=1)
        key = caller.key(self._salt_for(conn, today))
        period = timedelta(seconds=self._limits.per_caller_period_s)
        window_start = _window_start(now, self._limits.per_caller_period_s)
        # Order matters twice: the first full counter names the refusal, and
        # a daily limit must win over the short one because it tells the
        # caller the truth about when to come back.
        return [
            _Counter("global", _GLOBAL_KEY, day_start, day_end, self._limits.daily_ceiling,
                     messages.DAILY_LIMIT_REACHED, "refused_daily"),
            _Counter("caller_day", key, day_start, day_end, self._limits.per_caller_daily_limit,
                     messages.DAILY_LIMIT_REACHED, "refused_caller_daily"),
            _Counter("caller", key, window_start, window_start + period,
                     self._limits.per_caller_limit,
                     messages.CALLER_LIMIT_REACHED, "refused_caller"),
        ]

    def _salt_for(self, conn: psycopg.Connection, today: date) -> bytes:
        if self._salt is not None and self._salt[0] == today:
            return self._salt[1]
        salt, created = UsageRepository.ensure_salt(conn, today, secrets.token_bytes(_SALT_BYTES))
        # Creating the day's salt happens once across every replica, which
        # makes it the natural moment to remove the days before.
        if created:
            UsageRepository.delete_before(conn, today, _day_start(today))
        self._salt = (today, salt)
        return salt

    @staticmethod
    def _charge(conn: psycopg.Connection, counters: list[_Counter]) -> dict[str, int]:
        """Charge every counter in one transaction, or none of them."""
        # A limit of zero refuses everything. It is checked here because the
        # counting statement always admits the first action of a window.
        for counter in counters:
            if counter.limit < 1:
                raise _LimitMet(counter)
        counts: dict[str, int] = {}
        # `_LimitMet` leaving this block rolls the transaction back, so the
        # counters charged before the full one are restored with it.
        with conn.transaction():
            for counter in counters:
                count = UsageRepository.increment_if_below(
                    conn, counter.scope, counter.key, counter.window_start, counter.limit
                )
                if count is None:
                    raise _LimitMet(counter)
                counts[counter.scope] = count
        return counts

    def _give_back(self, counters: list[_Counter], route: str, caller: Caller) -> None:
        try:
            with open_connection(self._settings) as conn, conn.transaction():
                for counter in counters:
                    UsageRepository.decrement(
                        conn, counter.scope, counter.key, counter.window_start
                    )
        except _STORE_FAULTS as exc:
            # The count stays spent, which errs on the safe side. Raising here
            # would replace the entry point's own refusal (a 404, a 409) with
            # a fault the caller can do nothing about.
            _logger.warning("usage give-back failed: %s", type(exc).__name__)
            return
        _log_decision(route, "given_back", caller)


@asynccontextmanager
async def reserved(limiter: UsageLimiter, caller: Caller, route: str) -> AsyncIterator[Reservation]:
    """`UsageLimiter.reserve` for async entry points: the blocking work runs in a thread."""
    reservation = await run_in_threadpool(limiter.reserve, caller, route)
    try:
        yield reservation
    finally:
        await run_in_threadpool(reservation.release_unless_confirmed)


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=UTC)


def _window_start(now: datetime, period_s: int) -> datetime:
    """The start of the fixed window `now` falls in: the clock rounded down to the period."""
    seconds = int(now.timestamp())
    return datetime.fromtimestamp(seconds - seconds % period_s, tz=UTC)


def _seconds_until(moment: datetime, now: datetime) -> int:
    # At least one second: `Retry-After: 0` would invite an immediate retry
    # into a window that has not yet turned.
    return max(1, math.ceil((moment - now).total_seconds()))


def _log_decision(
    route: str,
    outcome: str,
    caller: Caller,
    *,
    counts: dict[str, int] | None = None,
    error_class: str | None = None,
) -> None:
    """
    One structured line per decision. It carries the route, the outcome, the
    counts and the number of forwarding-header entries — never an address and
    never a caller's key, so the log cannot be used to follow a visitor.
    """
    record: dict[str, object] = {
        "event": "usage_limit",
        "route": route,
        "outcome": outcome,
        "forwarded_entries": caller.forwarded_entries,
    }
    if counts is not None:
        record["counts"] = counts
    if error_class is not None:
        record["error_class"] = error_class
    _logger.info(json.dumps(record, sort_keys=True))
