"""
Tests for rule 1 of Prompt 37: a claim the Validator rules not covered goes to
a person, and the Adjuster and the Guardrail are not run — by any path.

The paths: the orchestrator directly; `POST /api/pipeline/run` and
`/replay`; the MCP `run_scenario` tool; a scripted claim carrying the
demonstration fixture's tag; `Adjuster.evaluate` and `Adjuster.estimate` called
by anything else; and the Adjuster test endpoint.

Posture as in `test_pipeline_scenarios`: the agents are real, the database is
real, and only the model layer is mocked — one `MockProvider` per agent — so
"not run" is asserted on the thing that matters: the Adjuster's and the
Guardrail's providers received no call, and neither wrote an audit row.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import numpy as np
import psycopg
import pytest
from fastapi.testclient import TestClient
from mcp.client import Client

from backend.app.agents import adjuster as adjuster_module
from backend.app.agents.adjuster import NOT_COVERED_REFUSAL, Adjuster, VerdictNotCovered
from backend.app.agents.doc_parser import DocParser
from backend.app.agents.guardrail import Guardrail
from backend.app.agents.validator import Validator
from backend.app.agents.validator_models import CitedChunk, ValidatorVerdict
from backend.app.api.pipeline import get_orchestrator_factory
from backend.app.audit.repository import AuditRepository
from backend.app.audit.verify import verify_chain
from backend.app.claims import ClaimsRepository
from backend.app.main import create_app
from backend.app.mcp.explain import compose_explanation
from backend.app.orchestrator.models import PipelineEvent
from backend.app.orchestrator.pipeline import PipelineOrchestrator
from backend.app.prompts import PromptLoader
from backend.app.runs.repository import RunsRepository
from backend.data.market_data import load_market_data
from backend.settings import Settings

from .conftest import MockProvider
from .test_adjuster_claimed_cap import _parsed
from .test_mcp_tools import _call, _structured
from .test_pipeline_scenarios import (
    POLICY,
    _adjuster_json,
    _audit_steps,
    _conn_factory,
    _doc_summary,
    _guardrail_json,
    _insert_chunk,
    _insert_claim,
)

FIVE_ROWS = [
    "pipeline_started",
    "doc_extract",
    "coverage_check",
    "escalation_decision",
    "pipeline_awaiting_human",
]
RULE_SENTENCE = "The Validator ruled the loss not covered"


@dataclass
class _Wired:
    """An orchestrator over real agents, with each agent's mock provider to inspect."""

    orchestrator: PipelineOrchestrator
    adjuster: MockProvider
    guardrail: MockProvider


def _verdict_json(chunk_id: UUID, section: str, *, covered: bool, confidence: float) -> str:
    return json.dumps(
        {
            "covered": covered,
            "confidence": confidence,
            "reasoning": "The loss falls under an exclusion in the retrieved policy text.",
            "policy_basis": section,
            "cited_chunks": [{"chunk_id": str(chunk_id), "section": section}],
        }
    )


def _wire(
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
    chunk: tuple[UUID, str],
    *,
    covered: bool = False,
    confidence: float = 0.92,
    conn: psycopg.Connection | None = None,
) -> _Wired:
    """
    Real agents, mock providers. With `conn` every agent shares the test's
    connection; without it each opens its own, as behind an HTTP request.
    """
    shared: dict[str, Any] = (
        {"connection_factory": lambda: _conn_factory(conn)} if conn is not None else {}
    )
    adjuster_provider = MockProvider(
        response_text=_adjuster_json("80000.00", 0.9, "Within the range for the loss.")
    )
    guardrail_provider = MockProvider(response_text=_guardrail_json([]))
    orchestrator = PipelineOrchestrator(
        doc_parser=DocParser(
            provider=MockProvider(response_text=_doc_summary()),
            prompt_loader=prompt_loader, settings=db_settings, **shared,
        ),
        validator=Validator(
            provider=MockProvider(
                response_text=_verdict_json(*chunk, covered=covered, confidence=confidence)
            ),
            prompt_loader=prompt_loader, embedder=stub_embedder, settings=db_settings, **shared,
        ),
        adjuster=Adjuster(
            provider=adjuster_provider, prompt_loader=prompt_loader,
            market_data=load_market_data(db_settings.adjuster.market_data_path),
            settings=db_settings, **shared,
        ),
        guardrail=Guardrail(
            provider=guardrail_provider, prompt_loader=prompt_loader,
            settings=db_settings, **shared,
        ),
        policy=POLICY,
        settings=db_settings,
        **shared,
    )
    return _Wired(orchestrator, adjuster_provider, guardrail_provider)


def _seed(
    conn: psycopg.Connection, db_settings: Settings, embedder: Callable[[str], np.ndarray]
) -> tuple[UUID, tuple[UUID, str]]:
    chunk = _insert_chunk(conn, embedder, str(db_settings.retrieval.policy_source_path))
    claim_id = _insert_claim(
        conn, claim_type="water_damage", amount=Decimal("85000.00"),
        narrative="Water seeped through the foundation over several months.",
    )
    return claim_id, chunk


def _payload(conn: psycopg.Connection, claim_id: UUID, step: str) -> dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT payload FROM audit_log WHERE claim_id = %s AND step = %s", (claim_id, step)
        )
        row = cur.fetchone()
    assert row is not None, f"no {step} row"
    payload: dict[str, Any] = row[0]
    return payload


def _status(conn: psycopg.Connection, claim_id: UUID) -> str:
    with conn.cursor() as cur:
        cur.execute("SELECT status FROM claims WHERE claim_id = %s", (claim_id,))
        row = cur.fetchone()
    assert row is not None
    status: str = row[0]
    return status


# --------------------------------------------------------------------------- #
# The orchestrator: the five-row run
# --------------------------------------------------------------------------- #


def test_not_covered_run_ends_with_a_person_and_five_rows(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    wired = _wire(db_settings, prompt_loader, stub_embedder, chunk, conn=clean_db)
    events: list[PipelineEvent] = []
    result = wired.orchestrator.run(claim_id, emit=events.append)

    assert result.status == "awaiting_human"
    assert result.adjuster_output is None and result.guardrail_output is None
    assert result.validator_output is not None and result.validator_output.covered is False
    assert result.escalation_decision is not None
    assert [r.name for r in result.escalation_decision.fired_rules] == ["validator_not_covered"]
    # Neither later agent was asked anything, and neither wrote a row.
    assert wired.adjuster.calls == [] and wired.guardrail.calls == []
    assert _audit_steps(clean_db, claim_id) == FIVE_ROWS
    assert _status(clean_db, claim_id) == "awaiting_human"
    assert verify_chain(clean_db).ok is True


def test_five_row_run_records_the_rule_set_and_the_reason(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    _wire(db_settings, prompt_loader, stub_embedder, chunk, conn=clean_db).orchestrator.run(
        claim_id
    )
    decision = _payload(clean_db, claim_id, "escalation_decision")
    assert decision["escalate"] is True
    assert decision["policy_version"] == 2
    assert decision["evaluated"] == "after_validator"
    assert decision["fired_rules"] == [
        {
            "name": "validator_not_covered",
            "rule_type": "hard",
            "description": RULE_SENTENCE,
            "observed_value": None,
        }
    ]
    terminal = _payload(clean_db, claim_id, "pipeline_awaiting_human")
    assert terminal["reason"] == "validator_not_covered"
    assert terminal["settlement"] is None
    assert terminal["fired_rule_names"] == ["validator_not_covered"]
    assert terminal["status"] == "awaiting_human"


def test_five_row_run_emits_nothing_for_the_two_agents(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    events: list[PipelineEvent] = []
    _wire(db_settings, prompt_loader, stub_embedder, chunk, conn=clean_db).orchestrator.run(
        claim_id, emit=events.append
    )
    assert [(e.event_type, getattr(e, "agent", None)) for e in events] == [
        ("pipeline_started", None),
        ("agent_started", "doc_parser"),
        ("agent_completed", "doc_parser"),
        ("agent_started", "validator"),
        ("agent_completed", "validator"),
        ("escalation_decision", None),
        ("pipeline_completed", None),
    ]
    completed = events[-1]
    assert getattr(completed, "status", None) == "awaiting_human"
    assert getattr(completed, "summary", None) == {
        "escalate": True,
        "fired_rules": ["validator_not_covered"],
        "reason": "validator_not_covered",
    }


def test_other_rules_decidable_at_that_point_are_recorded_alongside(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    _wire(
        db_settings, prompt_loader, stub_embedder, chunk, confidence=0.4, conn=clean_db
    ).orchestrator.run(claim_id)
    names = [r["name"] for r in _payload(clean_db, claim_id, "escalation_decision")["fired_rules"]]
    assert names == ["validator_not_covered", "validator_confidence_floor"]
    assert _audit_steps(clean_db, claim_id) == FIVE_ROWS


def test_covered_run_is_unchanged_but_for_the_two_new_keys(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    wired = _wire(db_settings, prompt_loader, stub_embedder, chunk, covered=True, conn=clean_db)
    events: list[PipelineEvent] = []
    result = wired.orchestrator.run(claim_id, emit=events.append)
    assert result.status == "settled"
    assert len(wired.adjuster.calls) == 1 and len(wired.guardrail.calls) == 1
    steps = _audit_steps(clean_db, claim_id)
    assert len(steps) == 7 and steps.count("escalation_decision") == 1
    decision = _payload(clean_db, claim_id, "escalation_decision")
    assert (decision["policy_version"], decision["evaluated"]) == (2, "after_guardrail")
    # No `reason` on an ordinary run, in the row or in the event.
    assert "reason" not in _payload(clean_db, claim_id, "pipeline_settled")
    assert getattr(events[-1], "summary", None) == {"escalate": False, "fired_rules": []}


def test_low_validator_confidence_on_a_covered_claim_still_runs_all_four(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    """A rule that fires early without the mark is not a reason to stop."""
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    wired = _wire(
        db_settings, prompt_loader, stub_embedder, chunk,
        covered=True, confidence=0.4, conn=clean_db,
    )
    result = wired.orchestrator.run(claim_id)
    assert result.status == "awaiting_human"
    assert len(wired.adjuster.calls) == 1
    assert len(_audit_steps(clean_db, claim_id)) == 7


def test_runs_repository_reads_the_five_row_run(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    result = _wire(
        db_settings, prompt_loader, stub_embedder, chunk, conn=clean_db
    ).orchestrator.run(claim_id)
    run = RunsRepository.get_run(clean_db, result.correlation_id)
    assert run is not None
    assert run.status == "awaiting_human"
    assert run.adjuster_output is None and run.guardrail_output is None
    assert run.validator_output is not None and run.validator_output.covered is False
    assert run.escalation_decision is not None
    assert [r.name for r in run.escalation_decision.fired_rules] == ["validator_not_covered"]
    summary = RunsRepository.list_runs_for_claim(clean_db, claim_id)[0]
    assert (summary.status, summary.escalate) == ("awaiting_human", True)


# --------------------------------------------------------------------------- #
# The HTTP endpoints and the MCP tool
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("route", ["run", "replay"])
def test_run_and_replay_endpoints_end_a_not_covered_claim_with_a_person(
    route: str,
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    wired = _wire(db_settings, prompt_loader, stub_embedder, chunk)
    if route == "replay":
        # A replay needs a prior run; the first one is the same not-covered run.
        wired.orchestrator.run(claim_id)
    app = create_app(db_settings)
    app.dependency_overrides[get_orchestrator_factory] = lambda: lambda _v: wired.orchestrator
    with TestClient(app) as client:
        resp = client.post(f"/api/pipeline/{route}/{claim_id}")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "awaiting_human"
    assert body["adjuster_output"] is None and body["guardrail_output"] is None
    assert [r["name"] for r in body["escalation_decision"]["fired_rules"]] == [
        "validator_not_covered"
    ]
    assert wired.adjuster.calls == [] and wired.guardrail.calls == []
    rows = AuditRepository.list_entries(clean_db, UUID(body["correlation_id"]))
    assert [row.step for row in rows] == FIVE_ROWS


def test_run_scenario_ends_a_not_covered_scripted_claim_with_a_person(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    The third scenario's claim carries the demonstration fixture's tag. With a
    not-covered verdict the fixture must not be loaded either: loading it is
    made to fail the test.
    """
    chunk = _insert_chunk(clean_db, stub_embedder, str(db_settings.retrieval.policy_source_path))
    wired = _wire(db_settings, prompt_loader, stub_embedder, chunk)

    def _fixture_must_not_load(_path: object) -> None:
        raise AssertionError("the demonstration fixture was loaded on a not-covered verdict")

    monkeypatch.setattr(adjuster_module, "_load_fixture_output", _fixture_must_not_load)

    async def scenario(client: Client) -> Any:
        return await client.call_tool("run_scenario", {"name": "coral_bay"})

    data = _structured(_call(db_settings, scenario, wired.orchestrator))  # type: ignore[arg-type]
    assert data["status"] == "awaiting_human"
    assert wired.adjuster.calls == [] and wired.guardrail.calls == []
    rows = AuditRepository.list_entries(clean_db, UUID(data["correlation_id"]))
    assert [row.step for row in rows] == FIVE_ROWS


# --------------------------------------------------------------------------- #
# The Adjuster's own refusal, for every caller that is not the orchestrator
# --------------------------------------------------------------------------- #


def _not_covered_verdict() -> ValidatorVerdict:
    return ValidatorVerdict(
        covered=False,
        confidence=0.9,
        reasoning="Gradual seepage is excluded.",
        policy_basis="Exclusions",
        cited_chunks=[CitedChunk(chunk_id=uuid4(), section="Exclusions")],
    )


def _bare_adjuster(
    conn: psycopg.Connection, db_settings: Settings, prompt_loader: PromptLoader
) -> tuple[Adjuster, MockProvider]:
    provider = MockProvider(response_text=_adjuster_json("80000.00", 0.9, "r"))
    adjuster = Adjuster(
        provider=provider, prompt_loader=prompt_loader,
        market_data=load_market_data(db_settings.adjuster.market_data_path),
        settings=db_settings, connection_factory=lambda: _conn_factory(conn),
    )
    return adjuster, provider


def test_adjuster_evaluate_refuses_a_not_covered_verdict(
    clean_db: psycopg.Connection, db_settings: Settings, prompt_loader: PromptLoader
) -> None:
    claim_id = _insert_claim(
        clean_db, claim_type="water_damage", amount=Decimal("85000.00"), narrative="Seepage."
    )
    adjuster, provider = _bare_adjuster(clean_db, db_settings, prompt_loader)
    with pytest.raises(VerdictNotCovered) as exc:
        adjuster.evaluate(
            claim_id, uuid4(),
            parsed_claim=_parsed("85000.00"), validator_verdict=_not_covered_verdict(),
        )
    assert str(exc.value) == NOT_COVERED_REFUSAL
    assert str(exc.value) == "The Validator's verdict is not covered, so the Adjuster is not run."
    # No model call, and no row saying the Adjuster ran.
    assert provider.calls == []
    assert _audit_steps(clean_db, claim_id) == []


def test_adjuster_estimate_refuses_a_not_covered_verdict(
    clean_db: psycopg.Connection, db_settings: Settings, prompt_loader: PromptLoader
) -> None:
    adjuster, provider = _bare_adjuster(clean_db, db_settings, prompt_loader)
    with pytest.raises(VerdictNotCovered):
        adjuster.estimate(_parsed("85000.00"), _not_covered_verdict())
    assert provider.calls == []


def test_refusal_is_a_value_error_so_agent_error_handling_still_catches_it() -> None:
    assert issubclass(VerdictNotCovered, ValueError)


def test_adjuster_test_endpoint_answers_409_on_a_not_covered_verdict(
    clean_db: psycopg.Connection, db_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The refusal comes before a provider is built: with no key in the
    # environment (as in CI) the answer is still the 409, not a failure.
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    body = {
        "doc_parser_output": _parsed("85000.00").model_dump(mode="json"),
        "validator_verdict": _not_covered_verdict().model_dump(mode="json"),
    }
    with TestClient(create_app(db_settings)) as client:
        resp = client.post("/api/agents/test/adjuster", json=body)
    assert resp.status_code == 409
    assert resp.json() == {
        "detail": "The Validator's verdict is not covered, so the Adjuster is not run."
    }


# --------------------------------------------------------------------------- #
# The MCP explanation of a five-row run
# --------------------------------------------------------------------------- #


def test_explain_decision_names_the_two_agents_not_run(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    stub_embedder: Callable[[str], np.ndarray],
) -> None:
    claim_id, chunk = _seed(clean_db, db_settings, stub_embedder)
    result = _wire(
        db_settings, prompt_loader, stub_embedder, chunk, conn=clean_db
    ).orchestrator.run(claim_id)
    claim = ClaimsRepository.get(clean_db, claim_id)
    assert claim is not None
    rows = AuditRepository.list_entries(clean_db, result.correlation_id)
    explanation = compose_explanation(
        result.correlation_id, claim, rows, verify_chain(clean_db)
    )
    assert explanation.outcome.status == "awaiting_human"
    assert explanation.outcome.settlement is None
    assert explanation.settlement is None and explanation.guardrail is None
    assert explanation.coverage is not None and explanation.coverage.covered is False
    assert explanation.escalation is not None
    assert [r.name for r in explanation.escalation.fired_rules] == ["validator_not_covered"]
    assert [n.model_dump() for n in explanation.agents_not_run] == [
        {"agent": "adjuster", "reason": "the Validator ruled the loss not covered"},
        {"agent": "guardrail", "reason": "there is no settlement reasoning to check"},
    ]
    assert [m.agent for m in explanation.models] == ["doc_parser", "validator"]
