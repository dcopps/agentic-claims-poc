"""Add `usage_counters` and `usage_salts` — the cap on model calls.

Prompt 34 limits how many model-calling actions one caller, and everyone
together, may start. The backend scales to zero and may run more than one
replica, so the counts cannot live in memory; they live here.

`usage_counters` holds one row per counter per window: the day's total across
everyone (`global`), one caller's total for the day (`caller_day`) and one
caller's total for the current short window (`caller`). A caller's `key` is a
keyed hash of the network address under that day's salt, never the address;
`usage_salts` holds the salt for each day, and deleting a day's salt makes
that day's hashes impossible to recompute.

**Deliberately not part of `audit_log` or `mcp_tool_calls`.** The Agents test
bench writes to neither; a run's audit rows are written as it proceeds, not
before it starts, so a count read from them could not stop two requests that
arrive together; and the audit chain records decisions on claims, not
bookkeeping about visitors.

Additive: no existing table or column changes. The downgrade drops both
tables, which loses at most one day of counts.

Revision ID: 0004_usage_limits
Revises: 0003_mcp_tool_calls
Create Date: 2026-11-18
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0004_usage_limits"
down_revision: str | None = "0003_mcp_tool_calls"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE usage_counters (
            scope         TEXT        NOT NULL
                          CHECK (scope IN ('caller', 'caller_day', 'global')),
            -- The keyed hash of a caller's address, a non-personal label
            -- (the MCP token's name), or 'all' for the global counter.
            key           TEXT        NOT NULL CHECK (length(key) > 0),
            window_start  TIMESTAMPTZ NOT NULL,
            count         INTEGER     NOT NULL CHECK (count >= 0),
            PRIMARY KEY (scope, key, window_start)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE usage_salts (
            day   DATE  PRIMARY KEY,
            salt  BYTEA NOT NULL CHECK (octet_length(salt) = 32)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS usage_counters")
    op.execute("DROP TABLE IF EXISTS usage_salts")
