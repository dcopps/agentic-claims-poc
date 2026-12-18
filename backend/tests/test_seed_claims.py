"""
seed_claims tests — primarily generator behaviour, with one DB-backed
insert + readback to confirm the round trip.
"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal

import psycopg

from backend.data.seed_claims import (
    JURISDICTIONS,
    SCENARIO_TAGS,
    generate_claims,
    insert_claims,
)


def test_generator_produces_nine_claims() -> None:
    claims = generate_claims()
    assert len(claims) == 9


def test_each_scripted_scenario_appears_exactly_once() -> None:
    claims = generate_claims()
    tags = Counter(c.scenario_tag for c in claims)
    for scenario in SCENARIO_TAGS:
        assert tags[scenario] == 1
    # Six untagged background claims.
    assert tags[None] == 6


def test_jurisdictions_drawn_from_locked_set() -> None:
    claims = generate_claims()
    for c in claims:
        assert c.jurisdiction in JURISDICTIONS


def test_generator_is_reproducible_byte_for_byte() -> None:
    a = generate_claims()
    b = generate_claims()
    assert [c.as_db_row() for c in a] == [c.as_db_row() for c in b]


def test_claim_numbers_are_unique() -> None:
    claims = generate_claims()
    numbers = [c.claim_number for c in claims]
    assert len(numbers) == len(set(numbers))


def test_reported_amounts_are_strictly_positive() -> None:
    for c in generate_claims():
        assert c.reported_amount > Decimal("0")


def test_insert_refuses_non_empty_table_without_truncate(
    clean_db: psycopg.Connection,
) -> None:
    claims = generate_claims()
    insert_claims(clean_db, claims, truncate_first=False)

    import pytest

    with pytest.raises(ValueError) as excinfo:
        insert_claims(clean_db, claims, truncate_first=False)
    assert "non-empty" in str(excinfo.value)


def test_insert_with_truncate_overwrites_cleanly(
    clean_db: psycopg.Connection,
) -> None:
    claims = generate_claims()
    insert_claims(clean_db, claims, truncate_first=False)
    inserted = insert_claims(clean_db, claims, truncate_first=True)
    assert inserted == 9

    with clean_db.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM claims")
        row = cur.fetchone()
    assert row is not None
    assert row[0] == 9


# --------------------------------------------------------------------------- #
# Prompt 37 — one source for the three scripted claims
# --------------------------------------------------------------------------- #
#
# Until Prompt 37 a test here required each scripted narrative to state its
# dollar figure "so Doc-Parser can extract claimed_amount". That has not been
# true since Phase 8.2: the amount comes from the claim record. The scripted
# claims now use the demonstration buttons' wording, read from one file.

import json  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

import pytest  # noqa: E402

from backend.app.mcp.scenarios import SCENARIO_NAMES, submission_for  # noqa: E402
from backend.data.seed_claims import (  # noqa: E402
    DEMO_CLAIMS_PATH,
    load_demo_claims,
    scripted_claims,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _file_entries() -> list[dict[str, Any]]:
    document = json.loads(DEMO_CLAIMS_PATH.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = document["claims"]
    return entries


def test_scripted_claims_are_the_file_word_for_word() -> None:
    entries = _file_entries()
    claims = scripted_claims()
    assert [c.scenario_tag for c in claims] == list(SCENARIO_TAGS)
    for claim, entry in zip(claims, entries, strict=True):
        submission = entry["submission"]
        assert claim.narrative == submission["narrative"]
        assert claim.claimant_name == submission["claimant_name"]
        assert str(claim.reported_amount) == submission["reported_amount"]
        assert claim.claim_type == submission["claim_type"]
        assert claim.loss_date.isoformat() == submission["loss_date"]
        assert claim.claim_number == entry["claim_number"]


def test_run_scenario_submits_the_file_wording() -> None:
    by_tag = {e["submission"]["scenario_tag"]: e["submission"] for e in _file_entries()}
    for name in SCENARIO_NAMES:
        submission = submission_for(name)
        assert submission.narrative == by_tag[submission.scenario_tag]["narrative"]


def test_verification_script_reads_the_same_file() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "verify_demo_scenarios", _REPO_ROOT / "scripts" / "verify-demo-scenarios.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # `dataclass` looks its module up in sys.modules while the class is built.
    import sys

    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        scenarios = module.load_scenarios()
    finally:
        del sys.modules[spec.name]
    entries = _file_entries()
    assert [s.claim for s in scenarios] == [e["submission"] for e in entries]
    assert [s.expected_status for s in scenarios] == [e["expected_status"] for e in entries]
    assert [s.expected_rule for s in scenarios] == [e["expected_rule"] for e in entries]


def test_frontend_copy_is_identical_to_the_source() -> None:
    copy = _REPO_ROOT / "frontend" / "src" / "fixtures" / "demoClaims.json"
    assert copy.read_text(encoding="utf-8") == DEMO_CLAIMS_PATH.read_text(encoding="utf-8")


def test_third_scenario_fixture_figure_equals_its_amount_claimed() -> None:
    """The cap is "not above": equal is not held. A later edit to either number is caught."""
    fixture = json.loads(
        (_REPO_ROOT / "backend/data/demo_fixtures/guardrail_adjuster.json").read_text()
    )
    third = next(c for c in scripted_claims() if c.scenario_tag == "guardrail_escalation")
    assert Decimal(fixture["recommended_settlement"]) == third.reported_amount


def test_missing_demo_claims_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError) as exc:
        load_demo_claims(tmp_path / "absent.json")
    assert "scripted claims file not found" in str(exc.value)


def test_malformed_demo_claims_file_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError) as exc:
        load_demo_claims(path)
    assert "not valid JSON" in str(exc.value)


def test_demo_claims_file_without_claims_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "empty.json"
    path.write_text('{"claims": []}', encoding="utf-8")
    with pytest.raises(ValueError) as exc:
        load_demo_claims(path)
    assert "non-empty 'claims' list" in str(exc.value)
