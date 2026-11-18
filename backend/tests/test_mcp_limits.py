"""
The cap on model calls at the MCP `run_scenario` tool (Prompt 34): refused
before the claim is submitted, in the tool's `code: message` style, recorded
like any other refusal; the read tools are never limited.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from mcp import Client
from mcp.types import CallToolResult

from backend.app.escalation.models import EscalationDecision
from backend.app.limits import messages
from backend.app.limits.repository import UsageRepository
from backend.app.main import create_app
from backend.app.mcp import ToolCallRepository
from backend.app.orchestrator.models import EventEmitter, PipelineResult
from backend.settings import Settings
from backend.tests.mcp_fixture import (
    insert_harborline_claim,
    seed_fixture_run,
    seed_human_decision,
)

LimitedSettings = Callable[..., Settings]


@dataclass
class _StubOrchestrator:
    ran: list[UUID] = field(default_factory=list)

    def run(
        self,
        claim_id: UUID,
        *,
        correlation_id: UUID | None = None,
        emit: EventEmitter | None = None,
        variant: str = "default",
    ) -> PipelineResult:
        self.ran.append(claim_id)
        return PipelineResult(
            status="settled",
            claim_id=claim_id,
            correlation_id=correlation_id or uuid4(),
            escalation_decision=EscalationDecision(
                escalate=False, fired_rules=[], reasoning="stub"
            ),
            doc_parser_output=None,
            validator_output=None,
            adjuster_output=None,
            guardrail_output=None,
            completed_at=datetime.now(UTC),
        )


def _call(
    settings: Settings,
    scenario: Callable[[Client], Awaitable[Any]],
    stub: _StubOrchestrator,
) -> Any:
    app = create_app(settings)
    with TestClient(app):
        app.state.orchestrator = stub

        async def run() -> Any:
            async with Client(app.state.mcp_server) as client:
                return await scenario(client)

        return asyncio.run(run())


def _error_text(result: CallToolResult) -> str:
    assert result.is_error is True
    return "".join(getattr(block, "text", "") for block in result.content)


def _count(conn: psycopg.Connection, table: str) -> int:
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {table}")  # noqa: S608 - fixed names
        return int((cur.fetchone() or (0,))[0])


def _used(conn: psycopg.Connection) -> int:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COALESCE(SUM(count), 0)::int FROM usage_counters WHERE scope = 'global'"
        )
        return int((cur.fetchone() or (0,))[0])


async def _harborline(client: Client) -> Any:
    return await client.call_tool("run_scenario", {"name": "harborline"})


def test_run_scenario_is_refused_at_the_daily_ceiling_and_submits_no_claim(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    stub = _StubOrchestrator()
    text = _error_text(_call(limited_settings(daily_ceiling=0), _harborline, stub))
    assert text.endswith(f"limit_reached: {messages.DAILY_LIMIT_REACHED}")
    assert stub.ran == []
    assert _count(clean_db, "claims") == 0 and _count(clean_db, "audit_log") == 0
    # The refused call is itself recorded, as every refusal is.
    row = ToolCallRepository.recent(clean_db, 1)[0]
    assert (row.tool, row.outcome, row.error_class) == ("run_scenario", "error", "ToolError")
    assert row.target is None


def test_run_scenario_is_refused_at_the_callers_limit(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    text = _error_text(
        _call(limited_settings(per_caller_limit=0), _harborline, _StubOrchestrator())
    )
    assert text.endswith(f"limit_reached: {messages.CALLER_LIMIT_REACHED}")
    assert _count(clean_db, "claims") == 0


def test_run_scenario_counts_one_under_the_tokens_label_then_is_refused(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    stub = _StubOrchestrator()

    async def twice(client: Client) -> Any:
        return [await _harborline(client), await _harborline(client)]

    first, second = _call(limited_settings(per_caller_limit=1), twice, stub)
    assert first.is_error is False
    assert "limit_reached:" in _error_text(second)
    assert len(stub.ran) == 1 and _count(clean_db, "claims") == 1 and _used(clean_db) == 1
    with clean_db.cursor() as cur:
        cur.execute("SELECT DISTINCT key FROM usage_counters WHERE scope = 'caller'")
        assert cur.fetchall() == [("mcp:shared-token",)]


def test_a_scenario_refused_for_another_reason_costs_nothing(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    closed = insert_harborline_claim(clean_db)
    cid = seed_fixture_run(clean_db, closed.claim_id)
    seed_human_decision(clean_db, closed.claim_id, cid, "rejected")

    async def scenario(client: Client) -> Any:
        return [
            await client.call_tool(
                "run_scenario", {"name": "harborline", "claim_id": str(closed.claim_id)}
            ),
            await client.call_tool(
                "run_scenario", {"name": "northwood", "claim_id": str(closed.claim_id)}
            ),
            await client.call_tool(
                "run_scenario", {"name": "harborline", "claim_id": str(uuid4())}
            ),
        ]

    results = _call(limited_settings(), scenario, _StubOrchestrator())
    texts = [_error_text(result) for result in results]
    assert "claim_closed:" in texts[0]
    assert "not_a_scripted_claim:" in texts[1]
    assert "not_found:" in texts[2]
    assert _used(clean_db) == 0


def test_the_read_tools_answer_while_the_limits_are_met(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    claim = insert_harborline_claim(clean_db)
    cid = seed_fixture_run(clean_db, claim.claim_id)

    async def scenario(client: Client) -> Any:
        refused = await _harborline(client)
        reads = [
            await client.call_tool("list_claims", {}),
            await client.call_tool("get_claim", {"claim_id": str(claim.claim_id)}),
            await client.call_tool("get_run", {"correlation_id": str(cid)}),
            await client.call_tool("explain_decision", {"correlation_id": str(cid)}),
            await client.call_tool("get_audit_trail", {"correlation_id": str(cid)}),
            await client.call_tool("verify_chain", {"correlation_id": str(cid)}),
            await client.call_tool("get_agent_instructions", {"agent": "validator"}),
        ]
        return refused, reads

    settings = limited_settings(daily_ceiling=0, per_caller_limit=0)
    refused, reads = _call(settings, scenario, _StubOrchestrator())
    assert refused.is_error is True
    assert [read.is_error for read in reads] == [False] * 7


def test_a_counter_that_cannot_be_read_refuses_the_tool(
    clean_db: psycopg.Connection,
    limited_settings: LimitedSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(*_args: object) -> None:
        raise psycopg.OperationalError("the database is away")

    monkeypatch.setattr(UsageRepository, "increment_if_below", broken)
    stub = _StubOrchestrator()
    text = _error_text(_call(limited_settings(), _harborline, stub))
    assert text.endswith(f"limit_unavailable: {messages.LIMIT_UNAVAILABLE}")
    assert stub.ran == [] and _count(clean_db, "claims") == 0


def test_the_tool_description_says_the_demonstration_is_limited(
    limited_settings: LimitedSettings,
) -> None:
    async def scenario(client: Client) -> Any:
        return await client.list_tools()

    listing = _call(limited_settings(), scenario, _StubOrchestrator())
    description = next(t.description for t in listing.tools if t.name == "run_scenario")
    assert "limit_reached" in description
