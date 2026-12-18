"""
Tests for the human-decision API.

A claim is seeded `awaiting_human` with a completed run (so there is a
correlation_id to attach the decision to). The happy paths assert the status flip
and the `agent="human"` audit entry; the guards cover not-awaiting, idempotency,
missing claim, and body validation.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid4

import psycopg
from fastapi.testclient import TestClient

from backend.app.audit import AuditEvent, AuditWriter
from backend.app.main import create_app
from backend.settings import Settings


def _insert_claim(conn: psycopg.Connection, status: str = "awaiting_human") -> UUID:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO claims (claim_number, line_of_business, claimant_name,
                policy_number, loss_date, reported_date, jurisdiction, narrative,
                claim_type, reported_amount, status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING claim_id
            """,
            (
                f"HUM-{uuid4().hex[:8].upper()}", "Commercial Property", "Acme Ltd",
                "POL-1", date(2026, 4, 1), date(2026, 4, 3), "United Kingdom",
                "Loss.", "fire", Decimal("850000.00"), status,
            ),
        )
        row = cur.fetchone()
    assert row is not None
    conn.commit()
    claim_id: UUID = row[0]
    return claim_id


def _seed_run(
    conn: psycopg.Connection, claim_id: UUID, *, not_covered: bool = False
) -> UUID:
    """
    Seed a run awaiting a person. By default it carries an Adjuster figure, as
    every escalated run did before Prompt 37. With `not_covered` it is the
    five-row shape: no Adjuster row, and the terminal row names the reason.
    """
    cid = uuid4()
    now = datetime.now(UTC)
    terminal: dict[str, object] = {"status": "awaiting_human", "completed_at": now.isoformat()}
    rows: list[tuple[Literal["orchestrator", "adjuster"], str, dict[str, object]]] = [
        ("orchestrator", "pipeline_started", {"claim_id": str(claim_id), "variant": "default"}),
    ]
    if not_covered:
        terminal["reason"] = "validator_not_covered"
    else:
        rows.append(
            ("adjuster", "settlement_estimate", {"output": {"recommended_settlement": "820000.00"}})
        )
    rows.append(("orchestrator", "pipeline_awaiting_human", terminal))
    for agent, step, payload in rows:
        AuditWriter(conn).append(
            AuditEvent(
                correlation_id=cid, claim_id=claim_id, agent=agent,
                step=step, payload=payload, created_at=now,
            )
        )
    return cid


def _decision(**over: object) -> dict[str, object]:
    base: dict[str, object] = {"decision": "approved", "decided_by": "A. Reviewer"}
    base.update(over)
    return base


def test_approve_settles_claim(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    claim_id = _insert_claim(clean_db)
    cid = _seed_run(clean_db, claim_id)
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(f"/api/claims/{claim_id}/human-decision", json=_decision())
    assert resp.status_code == 200
    assert resp.json()["status"] == "settled"
    # Prompt 31: the response reads the decision back from the row just written.
    assert resp.json()["human_decision"] == "approved"
    with clean_db.cursor() as cur:
        cur.execute(
            "SELECT agent, step FROM audit_log WHERE correlation_id = %s "
            "AND agent = 'human'",
            (cid,),
        )
        rows = cur.fetchall()
    assert ("human", "human_approval") in rows


def test_reject_aborts_claim(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    claim_id = _insert_claim(clean_db)
    _seed_run(clean_db, claim_id)
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(
            f"/api/claims/{claim_id}/human-decision",
            json=_decision(decision="rejected", comment="Insufficient evidence."),
        )
    assert resp.status_code == 200
    assert resp.json()["status"] == "aborted"
    assert resp.json()["human_decision"] == "rejected"


def test_decision_on_non_awaiting_claim_409(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    claim_id = _insert_claim(clean_db, status="received")
    _seed_run(clean_db, claim_id)
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(f"/api/claims/{claim_id}/human-decision", json=_decision())
    assert resp.status_code == 409
    assert "not awaiting human review" in resp.json()["detail"]


def test_decision_is_idempotent(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    claim_id = _insert_claim(clean_db)
    _seed_run(clean_db, claim_id)
    with TestClient(create_app(db_settings)) as client:
        first = client.post(f"/api/claims/{claim_id}/human-decision", json=_decision())
        second = client.post(f"/api/claims/{claim_id}/human-decision", json=_decision())
    assert first.status_code == 200
    assert second.status_code == 409  # now settled, cannot decide again


def test_decision_missing_claim_404(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(f"/api/claims/{uuid4()}/human-decision", json=_decision())
    assert resp.status_code == 404


def test_decision_rejects_blank_decided_by(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    claim_id = _insert_claim(clean_db)
    _seed_run(clean_db, claim_id)
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(
            f"/api/claims/{claim_id}/human-decision", json=_decision(decided_by="   ")
        )
    assert resp.status_code == 422


def test_decision_rejects_oversized_comment(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    claim_id = _insert_claim(clean_db)
    _seed_run(clean_db, claim_id)
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(
            f"/api/claims/{claim_id}/human-decision",
            json=_decision(comment="x" * 1001),
        )
    assert resp.status_code == 422


# --------------------------------------------------------------------------- #
# Prompt 37 — a run with no recommended settlement cannot be approved
# --------------------------------------------------------------------------- #


def _claim_number(conn: psycopg.Connection, claim_id: UUID) -> str:
    with conn.cursor() as cur:
        cur.execute("SELECT claim_number FROM claims WHERE claim_id = %s", (claim_id,))
        row = cur.fetchone()
    assert row is not None
    number: str = row[0]
    return number


def test_approve_is_refused_on_a_run_ruled_not_covered(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    claim_id = _insert_claim(clean_db)
    cid = _seed_run(clean_db, claim_id, not_covered=True)
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(f"/api/claims/{claim_id}/human-decision", json=_decision())
    assert resp.status_code == 409
    assert resp.json()["detail"] == (
        f"claim {_claim_number(clean_db, claim_id)} has no recommended settlement to "
        "approve: the Validator ruled the loss not covered"
    )
    # Nothing was written and the claim is still with a person.
    with clean_db.cursor() as cur:
        cur.execute(
            "SELECT count(*) FROM audit_log WHERE correlation_id = %s AND agent = 'human'",
            (cid,),
        )
        assert cur.fetchone() == (0,)
        cur.execute("SELECT status FROM claims WHERE claim_id = %s", (claim_id,))
        assert cur.fetchone() == ("awaiting_human",)


def test_reject_confirms_a_run_ruled_not_covered(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    claim_id = _insert_claim(clean_db)
    cid = _seed_run(clean_db, claim_id, not_covered=True)
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(
            f"/api/claims/{claim_id}/human-decision", json=_decision(decision="rejected")
        )
    assert resp.status_code == 200
    assert resp.json()["status"] == "aborted"
    assert resp.json()["human_decision"] == "rejected"
    with clean_db.cursor() as cur:
        cur.execute(
            "SELECT step FROM audit_log WHERE correlation_id = %s AND agent = 'human'", (cid,)
        )
        assert cur.fetchall() == [("human_rejection",)]


def test_approve_is_refused_on_any_run_with_no_figure(
    clean_db: psycopg.Connection, db_settings: Settings
) -> None:
    """The guard is "no figure on record", not the one reason that produces it today."""
    claim_id = _insert_claim(clean_db)
    now = datetime.now(UTC)
    cid = uuid4()
    for step in ("pipeline_started", "pipeline_awaiting_human"):
        AuditWriter(clean_db).append(
            AuditEvent(
                correlation_id=cid, claim_id=claim_id, agent="orchestrator",
                step=step, payload={"completed_at": now.isoformat()}, created_at=now,
            )
        )
    with TestClient(create_app(db_settings)) as client:
        resp = client.post(f"/api/claims/{claim_id}/human-decision", json=_decision())
    assert resp.status_code == 409
    assert resp.json()["detail"] == (
        f"claim {_claim_number(clean_db, claim_id)} has no recommended settlement to approve"
    )
