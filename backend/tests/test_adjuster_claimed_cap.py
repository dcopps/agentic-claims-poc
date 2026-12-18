"""
Tests for the cap at the amount claimed (Prompt 37, rule 2).

No settlement is ever above the amount claimed, by any path: the model's answer
in a run, the test endpoint's `estimate`, and the demonstration fixture all go
through `_apply_claimed_cap`. The model is shown the *offered* range — the
market range with its ceiling lowered to the amount claimed — and a figure above
the amount claimed that is still inside the market range is held, with the
model's own figure kept in the audit row beside it.

The database is real (`clean_db`); only the model is mocked.
"""

from __future__ import annotations

import json
import random
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import psycopg
import pytest

from backend.app.agents import adjuster as adjuster_module
from backend.app.agents.adjuster import (
    Adjuster,
    ClaimedCap,
    _apply_claimed_cap,
    offered_range,
)
from backend.app.agents.adjuster_models import AdjusterOutput
from backend.app.agents.doc_parser_models import DocParserOutput
from backend.app.agents.validator_models import CitedChunk, ValidatorVerdict
from backend.app.prompts import PromptLoader
from backend.data.market_data import MarketDataTable, MarketRange, load_market_data
from backend.settings import Settings

from .conftest import MockProvider
from .test_adjuster import _build_adjuster, _insert_claim_stub, _valid_output_json

_TABLE: MarketDataTable = load_market_data(Path("backend/data/market_data.yaml"))


def _parsed(amount: str, claim_type: str = "water_damage") -> DocParserOutput:
    return DocParserOutput(
        loss_date=date(2026, 4, 18),
        jurisdiction="United Kingdom",
        claim_type=claim_type,
        claimed_amount=Decimal(amount),
        claimant_identifier="Harborline Logistics Ltd",
        narrative_summary="Burst supply line flooded the warehouse mezzanine.",
    )


def _covered() -> ValidatorVerdict:
    return ValidatorVerdict(
        covered=True,
        confidence=0.88,
        reasoning="Water damage maps cleanly to the named-perils list.",
        policy_basis="Named Perils Covered",
        cited_chunks=[CitedChunk(chunk_id=uuid4(), section="Named Perils Covered")],
    )


def _adjuster(
    conn: psycopg.Connection, provider: MockProvider, settings: Settings, loader: PromptLoader
) -> Adjuster:
    return _build_adjuster(
        conn=conn,
        provider=provider,
        db_settings=settings,
        prompt_loader=loader,
        market_data_table=_TABLE,
    )


def _audit_payload(conn: psycopg.Connection, claim_id: UUID) -> dict[str, object]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT payload FROM audit_log WHERE claim_id = %s AND step = 'settlement_estimate'",
            (claim_id,),
        )
        row = cur.fetchone()
    assert row is not None
    payload: dict[str, object] = row[0]
    return payload


# --------------------------------------------------------------------------- #
# The offered range
# --------------------------------------------------------------------------- #


def _range(floor: str, ceiling: str) -> MarketRange:
    return MarketRange(
        claim_type="water_damage", severity="moderate",
        floor=Decimal(floor), ceiling=Decimal(ceiling),
    )


def test_offered_ceiling_is_the_amount_claimed() -> None:
    offered = offered_range(_range("50000", "200000"), Decimal("85000.00"))
    assert (offered.floor, offered.ceiling) == (Decimal("50000"), Decimal("85000.00"))
    assert (offered.claim_type, offered.severity) == ("water_damage", "moderate")


def test_offered_range_is_a_single_figure_below_the_market_floor() -> None:
    offered = offered_range(_range("120000", "600000"), Decimal("110000"))
    assert offered.floor == offered.ceiling == Decimal("110000")


def test_offered_range_is_the_market_range_when_the_amount_is_above_it() -> None:
    offered = offered_range(_range("50000", "200000"), Decimal("900000"))
    assert (offered.floor, offered.ceiling) == (Decimal("50000"), Decimal("200000"))


def test_offered_range_at_the_floor_is_that_figure() -> None:
    offered = offered_range(_range("50000", "200000"), Decimal("50000"))
    assert offered.floor == offered.ceiling == Decimal("50000")


# --------------------------------------------------------------------------- #
# In a run: what the model is shown, and what happens to its answer
# --------------------------------------------------------------------------- #


def test_model_is_shown_the_offered_range_and_never_the_market_ceiling(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    claim_id = _insert_claim_stub(clean_db)
    mock_provider.response_text = _valid_output_json("80000.00")
    _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
        claim_id, uuid4(), parsed_claim=_parsed("85000.00"), validator_verdict=_covered()
    )
    user = mock_provider.calls[0].user
    assert "**[50000, 85000.00]**" in user
    assert "200000" not in user
    system = mock_provider.calls[0].system
    assert (
        "The ceiling you are given is never above the amount claimed: "
        "the insurer does not pay more than was asked." in system
    )
    assert (
        "When floor and ceiling are the same figure, recommend that figure "
        "and explain the damage scope as usual." in system
    )


def test_figure_above_the_amount_claimed_is_held_and_both_figures_recorded(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    claim_id = _insert_claim_stub(clean_db)
    # 104_000 is inside the market range (50k..200k) and above the 85_000 claimed.
    mock_provider.response_text = _valid_output_json("104000.00")
    result = _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
        claim_id, uuid4(), parsed_claim=_parsed("85000.00"), validator_verdict=_covered()
    )
    assert result.output.recommended_settlement == Decimal("85000.00")
    assert result.market_range.ceiling == Decimal("85000.00")
    payload = _audit_payload(clean_db, claim_id)
    assert payload["claimed_cap"] == {
        "amount_claimed": "85000.00",
        "offered_floor": "50000",
        "offered_ceiling": "85000.00",
        "model_figure": "104000.00",
        "held": True,
    }
    output = payload["output"]
    assert isinstance(output, dict)
    assert output["recommended_settlement"] == "85000.00"
    # The model's words are left exactly as written; only the figure is held.
    assert output["reasoning"] == json.loads(mock_provider.response_text)["reasoning"]
    # The market table's own range keeps its meaning.
    assert payload["market_data"] == {
        "claim_type": "water_damage", "severity": "moderate",
        "floor": "50000", "ceiling": "200000",
    }
    assert payload["error"] is None


def test_figure_at_the_amount_claimed_is_not_held(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    claim_id = _insert_claim_stub(clean_db)
    mock_provider.response_text = _valid_output_json("85000.00")
    result = _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
        claim_id, uuid4(), parsed_claim=_parsed("85000.00"), validator_verdict=_covered()
    )
    assert result.output.recommended_settlement == Decimal("85000.00")
    cap = _audit_payload(clean_db, claim_id)["claimed_cap"]
    assert isinstance(cap, dict)
    assert cap["held"] is False
    assert cap["model_figure"] == "85000.00"


def test_figure_below_the_offered_floor_is_rejected_not_held(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    claim_id = _insert_claim_stub(clean_db)
    mock_provider.response_text = _valid_output_json("49999.00")
    with pytest.raises(ValueError) as exc:
        _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
            claim_id, uuid4(), parsed_claim=_parsed("85000.00"), validator_verdict=_covered()
        )
    assert "outside the market range [50000, 200000]" in str(exc.value)
    assert "got 49999.00" in str(exc.value)
    payload = _audit_payload(clean_db, claim_id)
    assert payload["output"] is None
    # The row still says what was offered; there is no figure to record.
    assert payload["claimed_cap"] == {
        "amount_claimed": "85000.00",
        "offered_floor": "50000",
        "offered_ceiling": "85000.00",
        "model_figure": None,
        "held": False,
    }


def test_figure_above_the_market_ceiling_is_rejected_not_held(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    claim_id = _insert_claim_stub(clean_db)
    mock_provider.response_text = _valid_output_json("200000.01")
    with pytest.raises(ValueError) as exc:
        _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
            claim_id, uuid4(), parsed_claim=_parsed("85000.00"), validator_verdict=_covered()
        )
    assert "refusing to silently clamp" in str(exc.value)
    assert _audit_payload(clean_db, claim_id)["output"] is None


def test_amount_below_the_market_floor_gives_a_single_figure_range(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    """A $110,000 fire claim sits in a band whose floor is $120,000."""
    claim_id = _insert_claim_stub(clean_db)
    mock_provider.response_text = _valid_output_json("110000.00")
    result = _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
        claim_id, uuid4(), parsed_claim=_parsed("110000", "fire"), validator_verdict=_covered()
    )
    assert "**[110000, 110000]**" in mock_provider.calls[0].user
    assert result.output.recommended_settlement == Decimal("110000.00")
    assert result.market_range.floor == result.market_range.ceiling == Decimal("110000")
    payload = _audit_payload(clean_db, claim_id)
    cap = payload["claimed_cap"]
    assert isinstance(cap, dict)
    assert (cap["offered_floor"], cap["offered_ceiling"], cap["held"]) == (
        "110000", "110000", False,
    )
    # Why the range was a single figure is on the row: the amount is below this floor.
    market = payload["market_data"]
    assert isinstance(market, dict)
    assert market["floor"] == "120000"


def test_single_figure_range_holds_a_model_that_answers_the_market_floor(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    claim_id = _insert_claim_stub(clean_db)
    mock_provider.response_text = _valid_output_json("120000.00")
    result = _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
        claim_id, uuid4(), parsed_claim=_parsed("110000", "fire"), validator_verdict=_covered()
    )
    assert result.output.recommended_settlement == Decimal("110000")
    cap = _audit_payload(clean_db, claim_id)["claimed_cap"]
    assert isinstance(cap, dict)
    assert (cap["model_figure"], cap["held"]) == ("120000.00", True)


# --------------------------------------------------------------------------- #
# The other two paths: the test endpoint's `estimate`, and the fixture
# --------------------------------------------------------------------------- #


def test_estimate_holds_a_figure_above_the_amount_claimed(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    mock_provider.response_text = _valid_output_json("150000.00")
    output, _meta = _adjuster(clean_db, mock_provider, db_settings, prompt_loader).estimate(
        _parsed("85000.00"), _covered()
    )
    assert output.recommended_settlement == Decimal("85000.00")
    assert "**[50000, 85000.00]**" in mock_provider.calls[0].user


def _insert_tagged_storm_claim(conn: psycopg.Connection) -> UUID:
    claim_id = _insert_claim_stub(conn)
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE claims SET scenario_tag = 'guardrail_escalation', "
            "claim_type = 'storm_complex', reported_amount = 1400000 WHERE claim_id = %s",
            (claim_id,),
        )
    conn.commit()
    return claim_id


def test_fixture_figure_above_its_claims_amount_is_held(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """In a test only: the shipped fixture's figure equals its claim's amount."""
    claim_id = _insert_tagged_storm_claim(clean_db)
    monkeypatch.setattr(
        adjuster_module,
        "_load_fixture_output",
        lambda _path: AdjusterOutput(
            recommended_settlement=Decimal("1500000.00"), confidence=0.82, reasoning="Fixture."
        ),
    )
    result = _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
        claim_id, uuid4(),
        parsed_claim=_parsed("1400000.00", "storm_complex"), validator_verdict=_covered(),
    )
    assert mock_provider.calls == []
    assert result.output.recommended_settlement == Decimal("1400000.00")
    payload = _audit_payload(clean_db, claim_id)
    assert payload["demo_fixture"] is True
    cap = payload["claimed_cap"]
    assert isinstance(cap, dict)
    assert (cap["model_figure"], cap["held"]) == ("1500000.00", True)


def test_shipped_fixture_is_not_held(
    clean_db: psycopg.Connection,
    db_settings: Settings,
    prompt_loader: PromptLoader,
    mock_provider: MockProvider,
) -> None:
    claim_id = _insert_tagged_storm_claim(clean_db)
    result = _adjuster(clean_db, mock_provider, db_settings, prompt_loader).evaluate(
        claim_id, uuid4(),
        parsed_claim=_parsed("1400000.00", "storm_complex"), validator_verdict=_covered(),
    )
    assert result.output.recommended_settlement == Decimal("1400000.00")
    cap = _audit_payload(clean_db, claim_id)["claimed_cap"]
    assert isinstance(cap, dict)
    assert (cap["model_figure"], cap["held"]) == ("1400000.00", False)


# --------------------------------------------------------------------------- #
# The property: whatever the amount and whatever the figure
# --------------------------------------------------------------------------- #


def test_no_accepted_settlement_ever_exceeds_the_amount_claimed() -> None:
    """
    Two thousand generated (claim type, amount claimed, model figure) triples.

    Each is either rejected outright or yields a settlement that is no more than
    the amount claimed, inside the offered range, and equal to the model's figure
    unless it was held. A fixed seed keeps a failure reproducible.
    """
    rng = random.Random(37)
    accepted = held = 0
    for _ in range(2000):
        claim_type = rng.choice(_TABLE.supported_claim_types())
        amount = Decimal(rng.randrange(1_000, 3_000_000))
        market = _TABLE.lookup(claim_type=claim_type, reported_amount=amount)
        cap = ClaimedCap(amount_claimed=amount, offered=offered_range(market, amount))
        figure = Decimal(rng.randrange(1, int(market.ceiling * 2)))
        output = AdjusterOutput(recommended_settlement=figure, confidence=0.8, reasoning="r")
        try:
            settled, recorded = _apply_claimed_cap(output, market, cap)
        except ValueError:
            assert figure < cap.offered.floor or figure > market.ceiling
            continue
        accepted += 1
        held += recorded.held
        assert settled.recommended_settlement <= amount
        assert cap.offered.contains(settled.recommended_settlement)
        assert recorded.model_figure == figure
        assert recorded.held == (figure > amount)
        if not recorded.held:
            assert settled.recommended_settlement == figure
    # The generator reaches both outcomes; a test that never held would prove nothing.
    assert accepted > 200 and held > 50
