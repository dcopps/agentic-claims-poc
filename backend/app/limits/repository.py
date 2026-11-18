"""
The usage counters and daily salts in Postgres.

Every statement here is a single atomic step, so the limiter can compose them
without a read-then-write gap: the increment refuses in the same statement
that would have counted, and the salt is created by whichever request arrives
first, with every other request reading that one.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

import psycopg

Scope = Literal["caller", "caller_day", "global"]


class UsageStoreError(RuntimeError):
    """The usage tables answered in a way the limiter cannot count on."""


class UsageRepository:
    """Static SQL helpers over `usage_counters` and `usage_salts`."""

    @staticmethod
    def increment_if_below(
        conn: psycopg.Connection, scope: Scope, key: str, window_start: datetime, limit: int
    ) -> int | None:
        """
        Count one action against a counter, unless it already stands at `limit`.

        Returns the new count, or `None` when the limit is met and nothing was
        counted. Postgres locks the row for the update, so two requests that
        arrive together are served in turn and cannot both pass a limit of one.
        """
        # The INSERT arm always admits the first action of a window, so a
        # limit below one cannot be enforced by this statement; the caller
        # must refuse it before asking.
        if limit < 1:
            raise ValueError(f"increment_if_below: limit must be >= 1; found {limit}")
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO usage_counters (scope, key, window_start, count)
                VALUES (%s, %s, %s, 1)
                ON CONFLICT (scope, key, window_start)
                DO UPDATE SET count = usage_counters.count + 1
                   WHERE usage_counters.count < %s
                RETURNING count
                """,
                (scope, key, window_start, limit),
            )
            row = cur.fetchone()
        return None if row is None else int(row[0])

    @staticmethod
    def decrement(
        conn: psycopg.Connection, scope: Scope, key: str, window_start: datetime
    ) -> None:
        """Give one counted action back; a counter never goes below zero."""
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE usage_counters SET count = count - 1
                WHERE scope = %s AND key = %s AND window_start = %s AND count > 0
                """,
                (scope, key, window_start),
            )

    @staticmethod
    def ensure_salt(conn: psycopg.Connection, day: date, candidate: bytes) -> tuple[bytes, bool]:
        """
        Return `day`'s salt, creating it from `candidate` if none exists.

        The second value says whether this call created it. Two requests
        racing to create the day's salt both end up with the same one: the
        loser's insert does nothing and it reads the winner's.
        """
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO usage_salts (day, salt) VALUES (%s, %s)
                ON CONFLICT (day) DO NOTHING
                RETURNING salt
                """,
                (day, candidate),
            )
            created = cur.fetchone()
            if created is not None:
                return bytes(created[0]), True
            cur.execute("SELECT salt FROM usage_salts WHERE day = %s", (day,))
            existing = cur.fetchone()
        # The insert found a row and the read did not: the row was deleted in
        # between. Counting under a salt nobody else holds would split one
        # caller into two, so refuse rather than invent one.
        if existing is None:
            raise UsageStoreError(f"usage_salts: the salt for {day} vanished while being read")
        return bytes(existing[0]), False

    @staticmethod
    def delete_before(conn: psycopg.Connection, day: date, day_start: datetime) -> None:
        """
        Remove every salt for a day before `day` and every counter whose
        window began before `day_start`, together.

        Once a day's salt is gone its hashes cannot be recomputed by anyone;
        the rows that held them go in the same transaction.
        """
        with conn.transaction(), conn.cursor() as cur:
            cur.execute("DELETE FROM usage_salts WHERE day < %s", (day,))
            cur.execute("DELETE FROM usage_counters WHERE window_start < %s", (day_start,))
