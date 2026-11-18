"""
Migration 0004 — the usage tables (Prompt 34). `clean_db` applies migrations
through 0004, so these assert the applied state: both tables exist with the
constraints the limiter relies on, and nothing else was changed.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import psycopg
import pytest

_WINDOW = datetime(2026, 11, 18, tzinfo=UTC)


def _columns(conn: psycopg.Connection, table: str) -> list[tuple[str, str, str]]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
            "WHERE table_name = %s ORDER BY ordinal_position",
            (table,),
        )
        return [(str(a), str(b), str(c)) for a, b, c in cur.fetchall()]


def test_the_head_revision_is_0004(clean_db: psycopg.Connection) -> None:
    with clean_db.cursor() as cur:
        cur.execute("SELECT version_num FROM alembic_version")
        assert cur.fetchone() == ("0004_usage_limits",)


def test_usage_counters_shape(clean_db: psycopg.Connection) -> None:
    assert _columns(clean_db, "usage_counters") == [
        ("scope", "text", "NO"),
        ("key", "text", "NO"),
        ("window_start", "timestamp with time zone", "NO"),
        ("count", "integer", "NO"),
    ]


def test_usage_salts_shape(clean_db: psycopg.Connection) -> None:
    assert _columns(clean_db, "usage_salts") == [("day", "date", "NO"), ("salt", "bytea", "NO")]


def test_no_column_anywhere_could_hold_an_address(clean_db: psycopg.Connection) -> None:
    # The usage tables hold a scope, a key (hash or label), a time, a number,
    # a day and a salt. Nothing typed or named for a network address exists.
    with clean_db.cursor() as cur:
        cur.execute(
            "SELECT table_name, column_name FROM information_schema.columns "
            "WHERE table_schema = 'public' AND (data_type IN ('inet', 'cidr') "
            "OR column_name ~* '(^|_)(ip|addr|address)(_|$)')"
        )
        assert cur.fetchall() == []


@pytest.mark.parametrize(
    "row",
    [
        ("visitor", "k", _WINDOW, 1),  # a scope outside the three
        ("caller", "", _WINDOW, 1),  # an empty key would merge every caller
        ("caller", "k", _WINDOW, -1),  # a count below zero
    ],
)
def test_usage_counters_refuses_bad_rows(
    clean_db: psycopg.Connection, row: tuple[str, str, datetime, int]
) -> None:
    with pytest.raises(psycopg.errors.CheckViolation), clean_db.cursor() as cur:
        cur.execute(
            "INSERT INTO usage_counters (scope, key, window_start, count) VALUES (%s, %s, %s, %s)",
            row,
        )


def test_one_row_per_counter_per_window(clean_db: psycopg.Connection) -> None:
    insert = "INSERT INTO usage_counters (scope, key, window_start, count) VALUES (%s, %s, %s, 1)"
    with clean_db.cursor() as cur:
        cur.execute(insert, ("global", "all", _WINDOW))
        with pytest.raises(psycopg.errors.UniqueViolation):
            cur.execute(insert, ("global", "all", _WINDOW))


def test_one_salt_per_day(clean_db: psycopg.Connection) -> None:
    with clean_db.cursor() as cur:
        cur.execute(
            "INSERT INTO usage_salts (day, salt) VALUES (%s, %s)", (date(2026, 11, 18), b"s" * 32)
        )
        with pytest.raises(psycopg.errors.UniqueViolation):
            cur.execute(
                "INSERT INTO usage_salts (day, salt) VALUES (%s, %s)",
                (date(2026, 11, 18), b"t" * 32),
            )
