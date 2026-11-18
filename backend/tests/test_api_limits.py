"""
The cap on model calls at the API (Prompt 34).

Each counted route is refused with 429, `Retry-After` and the sentence; each
uncounted route stays open while every limit is met; a refusal writes nothing;
and a request refused for another reason (404, 409, 422) costs the caller
nothing. The orchestrator and the model provider are stubbed, so no model is
called.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend.app.api import agents_test
from backend.app.api.pipeline import get_event_bus, get_orchestrator_factory
from backend.app.escalation.models import EscalationDecision
from backend.app.limits import messages
from backend.app.main import create_app
from backend.app.orchestrator.models import EventEmitter, PipelineEvent, PipelineResult
from backend.settings import RateLimitSettings, Settings
from backend.tests.conftest import MockProvider
from backend.tests.mcp_fixture import (
    insert_harborline_claim,
    seed_fixture_run,
    seed_human_decision,
)

LimitedSettings = Callable[..., Settings]

_PROBE_BODY = {"narrative": "A burst pipe flooded the stock room."}
_FORWARDED = "x-forwarded-for"


@dataclass
class _StubOrchestrator:
    """Records each run it is asked for; returns the status it was built with."""

    status: str = "settled"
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
            status=self.status,  # type: ignore[arg-type]
            claim_id=claim_id,
            correlation_id=correlation_id or uuid4(),
            escalation_decision=EscalationDecision(
                escalate=self.status != "settled", fired_rules=[], reasoning="stub"
            ),
            doc_parser_output=None,
            validator_output=None,
            adjuster_output=None,
            guardrail_output=None,
            completed_at=datetime.now(UTC),
        )


class _EmptyBus:
    async def subscribe(self, correlation_id: UUID) -> AsyncIterator[PipelineEvent]:
        return
        yield  # pragma: no cover - makes this an async generator


def _client(settings: Settings, stub: _StubOrchestrator | None = None) -> TestClient:
    app = create_app(settings)
    orchestrator = stub or _StubOrchestrator()
    app.dependency_overrides[get_orchestrator_factory] = lambda: lambda _variant: orchestrator
    app.dependency_overrides[get_event_bus] = lambda: _EmptyBus()
    return TestClient(app)


def _table_counts(conn: psycopg.Connection) -> dict[str, int]:
    counts: dict[str, int] = {}
    with conn.cursor() as cur:
        for table in ("claims", "audit_log", "mcp_tool_calls", "usage_salts"):
            cur.execute(f"SELECT COUNT(*) FROM {table}")  # noqa: S608 - fixed names
            counts[table] = (cur.fetchone() or (0,))[0]
        cur.execute("SELECT COALESCE(SUM(count), 0)::int FROM usage_counters")
        counts["usage"] = (cur.fetchone() or (0,))[0]
    return counts


def _used(conn: psycopg.Connection) -> int:
    """Actions counted against the day's ceiling."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT COALESCE(SUM(count), 0)::int FROM usage_counters WHERE scope = 'global'"
        )
        return int((cur.fetchone() or (0,))[0])


# --------------------------------------------------------------------------- #
# The shipped default
# --------------------------------------------------------------------------- #


def test_the_limits_ship_switched_on() -> None:
    # The suite switches them off through the environment (conftest); the
    # model's own default is what a deployment with nothing set receives.
    shipped = RateLimitSettings()
    assert shipped.enabled is True
    assert (shipped.per_caller_limit, shipped.per_caller_period_s) == (5, 600)
    assert (shipped.per_caller_daily_limit, shipped.daily_ceiling) == (12, 30)
    assert shipped.trusted_proxy_hops == 0


# --------------------------------------------------------------------------- #
# Each counted route is refused
# --------------------------------------------------------------------------- #

_ROUTES = ["run", "replay", "doc-parser", "validator", "adjuster", "guardrail"]


def _post(client: TestClient, route: str, claim_id: UUID) -> Any:
    if route in ("run", "replay"):
        return client.post(f"/api/pipeline/{route}/{claim_id}")
    # The limit is checked by the handler's first statement, so the body must
    # be valid enough to reach it; an invalid one is a 422 that counts nothing.
    bodies: dict[str, dict[str, Any]] = {
        "doc-parser": _PROBE_BODY,
        "validator": {**_PROBE_BODY, "claim_type": "water_damage"},
        "adjuster": _ADJUSTER_BODY,
        "guardrail": _GUARDRAIL_BODY,
    }
    return client.post(f"/api/agents/test/{route}", json=bodies[route])


_CHUNK_ID = "11111111-1111-4111-8111-111111111111"
_VERDICT = {
    "covered": True,
    "confidence": 0.9,
    "reasoning": "Water damage from a burst pipe is a named peril.",
    "policy_basis": "Named Perils",
    "cited_chunks": [{"chunk_id": _CHUNK_ID, "section": "Named Perils"}],
}
_DOC = {
    "loss_date": "2026-04-18",
    "jurisdiction": "United Kingdom",
    "claim_type": "water_damage",
    "claimed_amount": "85000.00",
    "claimant_identifier": "Harborline Logistics Ltd",
    "narrative_summary": "A burst pipe flooded the stock room.",
}
_ADJUSTER_BODY: dict[str, Any] = {"doc_parser_output": _DOC, "validator_verdict": _VERDICT}
_GUARDRAIL_BODY: dict[str, Any] = {
    "adjuster_output": {
        "recommended_settlement": "80000.00",
        "confidence": 0.9,
        "reasoning": "Within the band for the loss.",
    },
    "retrieved_chunks": [],
}


@pytest.mark.parametrize("route", _ROUTES)
def test_each_counted_route_is_refused_at_the_daily_ceiling(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings, route: str
) -> None:
    claim = insert_harborline_claim(clean_db)
    seed_fixture_run(clean_db, claim.claim_id)  # so replay has something to replay
    before = _table_counts(clean_db)
    stub = _StubOrchestrator()
    with _client(limited_settings(daily_ceiling=0), stub) as client:
        resp = _post(client, route, claim.claim_id)
    if resp.status_code == 422:
        pytest.fail(f"the {route} body did not reach the handler: {resp.json()}")
    assert resp.status_code == 429
    assert resp.json() == {"detail": messages.DAILY_LIMIT_REACHED}
    assert 1 <= int(resp.headers["retry-after"]) <= 86_400
    assert stub.ran == []
    # The refusal wrote nothing: no claim, no run, no audit row, no count.
    after = _table_counts(clean_db)
    assert {k: after[k] for k in ("claims", "audit_log", "mcp_tool_calls", "usage")} == {
        k: before[k] for k in ("claims", "audit_log", "mcp_tool_calls", "usage")
    }


@pytest.mark.parametrize("route", _ROUTES)
def test_each_counted_route_is_refused_at_the_callers_limit(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings, route: str
) -> None:
    claim = insert_harborline_claim(clean_db)
    with _client(limited_settings(per_caller_limit=0)) as client:
        resp = _post(client, route, claim.claim_id)
    assert resp.status_code == 429
    assert resp.json() == {"detail": messages.CALLER_LIMIT_REACHED}
    assert 1 <= int(resp.headers["retry-after"]) <= 600
    assert _used(clean_db) == 0


def test_runs_are_allowed_up_to_the_limit_then_refused_and_counted_once_each(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    claim = insert_harborline_claim(clean_db)
    stub = _StubOrchestrator()
    with _client(limited_settings(per_caller_limit=2), stub) as client:
        codes = [client.post(f"/api/pipeline/run/{claim.claim_id}").status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    assert len(stub.ran) == 2 and _used(clean_db) == 2


def test_the_limit_holds_across_a_restart_of_the_application(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    claim = insert_harborline_claim(clean_db)
    settings = limited_settings(daily_ceiling=1)
    with _client(settings) as first:
        assert first.post(f"/api/pipeline/run/{claim.claim_id}").status_code == 200
    with _client(settings) as second:  # a new application on the same database
        resp = second.post(f"/api/pipeline/run/{claim.claim_id}")
    assert resp.status_code == 429 and resp.json() == {"detail": messages.DAILY_LIMIT_REACHED}


def test_callers_are_told_apart_by_the_trusted_header_entry_only(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    claim = insert_harborline_claim(clean_db)
    url = f"/api/pipeline/run/{claim.claim_id}"
    with _client(limited_settings(per_caller_limit=1, trusted_proxy_hops=1)) as client:
        assert client.post(url, headers={_FORWARDED: "203.0.113.7"}).status_code == 200
        # A forged left-hand entry does not make the same caller a new one …
        forged = client.post(url, headers={_FORWARDED: "1.2.3.4, 203.0.113.7"})
        assert forged.status_code == 429
        # … and a different address is a different caller.
        assert client.post(url, headers={_FORWARDED: "198.51.100.9"}).status_code == 200


def test_a_probe_counts_one_and_is_refused_after_the_limit(
    clean_db: psycopg.Connection,
    limited_settings: LimitedSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = MockProvider(response_text="A burst pipe flooded the stock room.")
    monkeypatch.setattr(agents_test, "get_provider", lambda *_args: provider)
    with _client(limited_settings(per_caller_limit=1)) as client:
        first = client.post("/api/agents/test/doc-parser", json=_PROBE_BODY)
        second = client.post("/api/agents/test/doc-parser", json=_PROBE_BODY)
    assert first.status_code == 200 and second.status_code == 429
    assert len(provider.calls) == 1 and _used(clean_db) == 1


def test_an_aborted_run_counts_one(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    claim = insert_harborline_claim(clean_db)
    with _client(limited_settings(), _StubOrchestrator(status="aborted")) as client:
        assert client.post(f"/api/pipeline/run/{claim.claim_id}").status_code == 200
    assert _used(clean_db) == 1


# --------------------------------------------------------------------------- #
# Refused for another reason: the action is given back
# --------------------------------------------------------------------------- #


def test_an_unknown_claim_is_a_404_that_costs_nothing(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    with _client(limited_settings()) as client:
        assert client.post(f"/api/pipeline/run/{uuid4()}").status_code == 404
        assert client.post(f"/api/pipeline/replay/{uuid4()}").status_code == 404
    assert _used(clean_db) == 0


def test_an_unknown_variant_is_a_404_that_costs_nothing(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    claim = insert_harborline_claim(clean_db)
    with _client(limited_settings()) as client:
        run = client.post(f"/api/pipeline/run/{claim.claim_id}?variant=v9_unreal")
        probe = client.post("/api/agents/test/doc-parser?variant=v9_unreal", json=_PROBE_BODY)
    assert (run.status_code, probe.status_code) == (404, 404)
    assert _used(clean_db) == 0


def test_a_closed_claim_a_run_in_flight_and_nothing_to_replay_are_409s_that_cost_nothing(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    closed = insert_harborline_claim(clean_db)
    cid = seed_fixture_run(clean_db, closed.claim_id)
    seed_human_decision(clean_db, closed.claim_id, cid, "approved")
    with clean_db.cursor() as cur:
        cur.execute(
            "INSERT INTO claims (claim_number, line_of_business, claimant_name, policy_number, "
            "loss_date, reported_date, jurisdiction, narrative, claim_type, reported_amount, "
            "status) SELECT 'LIM-' || n, line_of_business, claimant_name, policy_number, "
            "loss_date, reported_date, jurisdiction, narrative, claim_type, reported_amount, "
            "'received' FROM claims, generate_series(1, 2) AS n RETURNING claim_id"
        )
        in_flight, never_run = (row[0] for row in cur.fetchall())
    seed_fixture_run(clean_db, in_flight, steps=("pipeline_started",))
    with _client(limited_settings()) as client:
        codes = [
            client.post(f"/api/pipeline/run/{closed.claim_id}").status_code,
            client.post(f"/api/pipeline/run/{in_flight}").status_code,
            client.post(f"/api/pipeline/replay/{never_run}").status_code,
        ]
    assert codes == [409, 409, 409]
    assert _used(clean_db) == 0


def test_a_malformed_request_is_a_422_that_counts_nothing(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    with _client(limited_settings()) as client:
        assert client.post("/api/pipeline/run/not-a-uuid").status_code == 422
        assert client.post("/api/agents/test/doc-parser", json={}).status_code == 422
    assert _table_counts(clean_db)["usage"] == 0


def test_the_limit_is_checked_before_the_404(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    # A caller over a limit learns nothing about whether a claim exists.
    with _client(limited_settings(daily_ceiling=0)) as client:
        assert client.post(f"/api/pipeline/run/{uuid4()}").status_code == 429


# --------------------------------------------------------------------------- #
# Uncounted routes stay open; failing closed
# --------------------------------------------------------------------------- #


def test_every_uncounted_route_stays_open_while_the_limits_are_met(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    claim = insert_harborline_claim(clean_db)
    cid = seed_fixture_run(clean_db, claim.claim_id)
    submission = {
        "claimant_name": "Open Route Ltd",
        "policy_number": "CP-1",
        "loss_date": "2026-04-18",
        "reported_date": "2026-04-19",
        "jurisdiction": "United Kingdom",
        "narrative": "A pipe burst.",
        "claim_type": "water_damage",
        "reported_amount": "1000.00",
    }
    with _client(limited_settings(daily_ceiling=0, per_caller_limit=0)) as client:
        assert client.post(f"/api/pipeline/run/{claim.claim_id}").status_code == 429
        gets = [
            "/health",
            "/api/claims",
            f"/api/claims/{claim.claim_id}",
            f"/api/claims/{claim.claim_id}/runs",
            "/api/runs",
            f"/api/runs/{cid}",
            f"/api/audit?correlation_id={cid}",
            f"/api/audit/verify/{cid}",
            "/api/agents/validator/prompt",
            "/api/mcp/tools",
            "/api/policy",
            f"/api/pipeline/stream/{cid}",
        ]
        statuses = {path: client.get(path).status_code for path in gets}
        submitted = client.post("/api/claims", json=submission)
        decided = client.post(
            f"/api/claims/{claim.claim_id}/human-decision",
            json={"decision": "approved", "decided_by": "A Tester"},
        )
    assert statuses == {path: 200 for path in gets}
    assert submitted.status_code == 201
    # Whatever the decision endpoint makes of this claim, it is not the limit.
    assert decided.status_code not in (429, 503)
    assert _used(clean_db) == 0


def test_a_counter_that_cannot_be_read_refuses_with_503(
    clean_db: psycopg.Connection,
    limited_settings: LimitedSettings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from backend.app.limits.repository import UsageRepository

    def broken(*_args: object) -> None:
        raise psycopg.OperationalError("the database is away")

    claim = insert_harborline_claim(clean_db)
    stub = _StubOrchestrator()
    monkeypatch.setattr(UsageRepository, "increment_if_below", broken)
    with _client(limited_settings(), stub) as client:
        run = client.post(f"/api/pipeline/run/{claim.claim_id}")
        probe = client.post("/api/agents/test/doc-parser", json=_PROBE_BODY)
        listing = client.get("/api/claims")
    for resp in (run, probe):
        assert resp.status_code == 503
        assert resp.json() == {"detail": messages.LIMIT_UNAVAILABLE}
        assert resp.headers["retry-after"] == "60"
    assert stub.ran == [] and listing.status_code == 200


def test_the_refusal_carries_the_cors_header_so_a_page_can_read_it(
    clean_db: psycopg.Connection, limited_settings: LimitedSettings
) -> None:
    settings = limited_settings(daily_ceiling=0)
    origin = settings.cors_allowed_origins[0]
    with _client(settings) as client:
        resp = client.post(f"/api/pipeline/run/{uuid4()}", headers={"origin": origin})
    assert resp.status_code == 429
    assert resp.headers["access-control-allow-origin"] == origin
