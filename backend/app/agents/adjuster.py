"""
Adjuster agent — structured settlement estimator.

Step-for-step:

  0. Refuse a verdict of *not covered*. No settlement is due on a loss
     the policy does not cover, so there is nothing to estimate. The
     orchestrator never sends one; the refusal is for every other caller.
  1. Look up the `(claim_type, severity)` cell in the market-data
     table. Severity is derived deterministically inside the table
     from the parsed claim's `claimed_amount` — never an
     LLM-supplied input. Lower its ceiling to the amount claimed: that
     is the *offered range*, the only range the model is shown.
  2. Build the user prompt via `PromptLoader`, threading the
     parsed claim, the validator's verdict, and the offered
     range as explicit placeholders. No inline f-strings.
  3. Call the model its settings select (Claude Haiku by default; Mistral
     Large under the `v1_mistral` variant) through the LLM Gateway with
     `response_format="json"`. The system prompt locks the schema.
  4. Parse the response into `AdjusterOutput`. **Re-validate** the
     value: below the offered floor or above the market table's own
     ceiling is a hard `ValueError`, never a silent clamp. A value
     above the amount claimed and inside the market range is **held**
     at the amount claimed: the insurer does not pay more than was
     asked. The model's own figure is kept beside the held one in the
     audit row, so the hold is on the record and never silent. Any
     `AdjusterResult` the agent emits has a settlement inside the
     offered range and never above the amount claimed.
  5. Write a complete audit-log entry under the supplied
     correlation id, including the market range, the offered range and
     the model's own figure, so the decision is reconstructable from
     the log alone.

The agent does not read the database directly: its `evaluate(...)`
input already carries the parsed claim and the validator's verdict
from earlier orchestrator steps. `claim_id` and `correlation_id` are
required for audit logging.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import UUID

import psycopg
from pydantic import ValidationError as PydanticValidationError

from backend.app.agents._shared import (
    CapturedRequest,
    ProbeMetadata,
    attach_request,
    probe_metadata,
)
from backend.app.agents._shared import (
    excerpt as _excerpt,
)
from backend.app.agents._shared import (
    extract_json_block as _extract_json_block,
)
from backend.app.agents._shared import (
    new_correlation_id as _new_correlation_id,
)
from backend.app.agents.adjuster_models import (
    AdjusterOutput,
    AdjusterResult,
)
from backend.app.agents.doc_parser_models import DocParserOutput
from backend.app.agents.outside_text import log_removed, marker_for, new_marker, shown_copy
from backend.app.agents.validator_models import ValidatorVerdict
from backend.app.audit import AuditEvent, AuditWriter
from backend.app.llm.provider import (
    LLMProvider,
    LLMProviderError,
    ProviderResponse,
)
from backend.app.prompts import PromptLoader
from backend.data.market_data import (
    MarketDataTable,
    MarketRange,
    load_market_data,
)
from backend.db.connection import open_connection
from backend.settings import Settings

# Excerpt budgets for the audit payload's input section. Sized to
# keep the JSONB row triage-readable without flooding it.
_REASONING_AUDIT_EXCERPT_CHARS = 1000
_VALIDATOR_REASONING_EXCERPT_CHARS = 500

# Locked audit step identifier.
_AUDIT_STEP_NAME = "settlement_estimate"

# Deterministic demo affordance (Phase 7). A seeded claim carrying one of these
# scenario tags returns the named fixture's Adjuster output instead of calling the
# LLM, so the demo reproduces reliably. The audit payload records `demo_fixture`
# truthfully, so the trail shows the output came from a fixture, not a model.
_DEMO_FIXTURES_DIR = Path("backend/data/demo_fixtures")
_SCENARIO_FIXTURES: dict[str, str] = {
    "guardrail_escalation": "guardrail_adjuster.json",
}
# Provider/model labels recorded in the audit when the demo fixture is used.
_DEMO_FIXTURE_PROVIDER = "demo_fixture"
_DEMO_FIXTURE_MODEL = "demo_fixture"

# The one sentence every refusal of a not-covered verdict carries. The test
# endpoint returns it as its 409 detail, so it is written for a reader.
NOT_COVERED_REFUSAL = "The Validator's verdict is not covered, so the Adjuster is not run."


class VerdictNotCovered(ValueError):
    """
    The Adjuster was asked to value a loss the Validator ruled not covered.

    A `ValueError` so that callers treating agent errors as one family still
    catch it, and its own class so the test endpoint can answer it as a refused
    request (409) and not as a broken one.
    """

    def __init__(self) -> None:
        super().__init__(NOT_COVERED_REFUSAL)


@dataclass(frozen=True)
class ClaimedCap:
    """
    How the amount claimed bounded one settlement estimate.

    `offered` is the range the model was shown: the market range with its
    ceiling lowered to the amount claimed. `model_figure` is the figure the
    model (or the demonstration fixture) gave, or None when it gave none.
    `held` is True when that figure was above the amount claimed and the
    settlement on record is the amount claimed instead.
    """

    amount_claimed: Decimal
    offered: MarketRange
    model_figure: Decimal | None = None
    held: bool = False

    def audit_block(self) -> dict[str, Any]:
        """The `claimed_cap` block of the audit payload (decimals as strings)."""
        return {
            "amount_claimed": str(self.amount_claimed),
            "offered_floor": str(self.offered.floor),
            "offered_ceiling": str(self.offered.ceiling),
            "model_figure": str(self.model_figure) if self.model_figure is not None else None,
            "held": self.held,
        }


class Adjuster:
    """Settlement-estimation agent with within-range LLM selection."""

    def __init__(
        self,
        *,
        provider: LLMProvider,
        prompt_loader: PromptLoader,
        market_data: MarketDataTable,
        settings: Settings,
        connection_factory: (
            Callable[[], AbstractContextManager[psycopg.Connection]] | None
        ) = None,
        marker_maker: Callable[[], str] = new_marker,
    ) -> None:
        self._provider: LLMProvider = provider
        self._prompt_loader: PromptLoader = prompt_loader
        self._market_data: MarketDataTable = market_data
        self._settings: Settings = settings
        # Makes the boundary marker for each model call. Random in production;
        # tests pass a fixed maker so the instructions sent can be asserted.
        self._marker_maker: Callable[[], str] = marker_maker
        self._connection_factory: Callable[
            [], AbstractContextManager[psycopg.Connection]
        ] = connection_factory or self._default_connection_factory

    @classmethod
    def with_defaults(
        cls, settings: Settings, *, provider: LLMProvider
    ) -> Adjuster:
        """Wire production collaborators, including the market-data load."""
        return cls(
            provider=provider,
            prompt_loader=PromptLoader(),
            market_data=load_market_data(settings.adjuster.market_data_path),
            settings=settings,
        )

    def evaluate(
        self,
        claim_id: UUID,
        correlation_id: UUID,
        *,
        parsed_claim: DocParserOutput,
        validator_verdict: ValidatorVerdict,
    ) -> AdjusterResult:
        """
        Run the settlement-estimate flow. Returns a typed
        `AdjusterResult` whose embedded value is inside the offered
        range and never above the amount claimed; raises
        `VerdictNotCovered` for a verdict of not covered; raises
        `ValueError` on any other precondition failure, parse failure,
        or out-of-bounds value; raises `LLMProviderError` on Gateway
        failure. An audit log entry is written on every exit path
        except the not-covered refusal: there the Adjuster did not run,
        and a row would say it had.
        """
        # Before the market lookup, the demonstration fixture and any model
        # call: nothing about a not-covered loss is to be valued by any path.
        _refuse_not_covered(validator_verdict)
        with self._connection_factory() as conn:
            market_range = self._lookup_market_range(parsed_claim)
            cap = ClaimedCap(
                amount_claimed=parsed_claim.claimed_amount,
                offered=offered_range(market_range, parsed_claim.claimed_amount),
            )
            # Deterministic demo path: a seeded scenario claim returns a fixture
            # instead of calling the model. Otherwise the live LLM path runs.
            fixture = self._load_demo_fixture(conn, claim_id, market_range, cap)
            response: ProviderResponse | None
            output: AdjusterOutput | None
            error: BaseException | None
            # The fixture path never calls the LLM, so no request was sent; `request`
            # stays None and the audit omits `llm_call.prompt` and
            # `llm_call.requested_model` (truthful — see `attach_request`). The live
            # path captures the literal prompt and requested model.
            request: CapturedRequest | None
            if fixture is not None:
                output, cap = fixture
                response, error, latency_ms, request = None, None, 0, None
            else:
                response, output, cap, error, latency_ms, request = self._invoke_llm(
                    brief=_brief_from(parsed_claim, validator_verdict),
                    market_range=market_range,
                    cap=cap,
                    run_id=correlation_id,
                )
            self._write_audit(
                conn=conn,
                correlation_id=correlation_id,
                claim_id=claim_id,
                parsed_claim=parsed_claim,
                validator_verdict=validator_verdict,
                market_range=market_range,
                cap=cap,
                response=response,
                output=output,
                latency_ms=latency_ms,
                error=error,
                demo_fixture=fixture is not None,
                request=request,
            )

            if error is not None:
                raise error
            assert output is not None
            model = response.model if response is not None else _DEMO_FIXTURE_MODEL
            return AdjusterResult(
                claim_id=claim_id,
                correlation_id=correlation_id,
                output=output,
                # The range the result is held to is the offered one: the
                # settlement on record is always inside it, which is not true of
                # the market range when the amount claimed is below its floor.
                market_range=cap.offered,
                model=model,
                latency_ms=latency_ms,
            )

    def estimate(
        self,
        parsed_claim: DocParserOutput,
        validator_verdict: ValidatorVerdict,
    ) -> tuple[AdjusterOutput, ProbeMetadata]:
        """
        Run the settlement-estimate LLM step — no audit, no claim (test bench).

        Looks up the market range for the parsed claim, calls the model, parses,
        range-checks and caps the output, and returns it with the LLM-call
        metadata. Reuses `evaluate`'s steps, the not-covered refusal and the cap
        at the amount claimed included; the only side effect is the APILogger
        record.
        """
        _refuse_not_covered(validator_verdict)
        market_range = self._lookup_market_range(parsed_claim)
        cap = ClaimedCap(
            amount_claimed=parsed_claim.claimed_amount,
            offered=offered_range(market_range, parsed_claim.claimed_amount),
        )
        response, output, _cap, error, latency_ms, _request = self._invoke_llm(
            brief=_brief_from(parsed_claim, validator_verdict),
            market_range=market_range,
            cap=cap,
        )
        if error is not None:
            raise error
        assert response is not None and output is not None
        return output, probe_metadata(response, latency_ms)

    # ------------------------------------------------------------------ #
    # Pipeline steps
    # ------------------------------------------------------------------ #

    def _lookup_market_range(self, parsed_claim: DocParserOutput) -> MarketRange:
        """Defensive wrapper around the table's lookup."""
        return self._market_data.lookup(
            claim_type=parsed_claim.claim_type,
            reported_amount=parsed_claim.claimed_amount,
        )

    def _load_demo_fixture(
        self,
        conn: psycopg.Connection,
        claim_id: UUID,
        market_range: MarketRange,
        cap: ClaimedCap,
    ) -> tuple[AdjusterOutput, ClaimedCap] | None:
        """
        Return the demo-fixture Adjuster output for a seeded scenario claim, with
        the cap applied, or None for a normal claim.

        Keyed on the claim's `scenario_tag` (already a demo marker). Fail-closed:
        a tagged claim whose fixture is missing, malformed, or out of range
        raises — it never silently falls through to a live call, which would
        defeat the determinism the fixture exists to provide. The fixture's
        figure goes through the same range check and the same hold as a model's,
        so the fixture is not a path to a settlement above the amount claimed.
        """
        scenario_tag = self._read_scenario_tag(conn, claim_id)
        fixture_name = (
            _SCENARIO_FIXTURES.get(scenario_tag) if scenario_tag is not None else None
        )
        if fixture_name is None:
            return None
        output = _load_fixture_output(_DEMO_FIXTURES_DIR / fixture_name)
        return _apply_claimed_cap(output, market_range, cap)

    def _read_scenario_tag(
        self, conn: psycopg.Connection, claim_id: UUID
    ) -> str | None:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT scenario_tag FROM claims WHERE claim_id = %s", (claim_id,)
            )
            row = cur.fetchone()
        if row is None:
            return None
        tag: str | None = row[0]
        return tag

    def _invoke_llm(
        self,
        *,
        brief: AdjusterBrief,
        market_range: MarketRange,
        cap: ClaimedCap,
        run_id: UUID | None = None,
    ) -> tuple[
        ProviderResponse | None,
        AdjusterOutput | None,
        ClaimedCap,
        BaseException | None,
        int,
        CapturedRequest,
    ]:
        """
        Build the prompt, call the provider, parse, range-check and cap the
        output. Returns `(response, output, cap, error, latency_ms, request)`.
        `request` is the literal prompt and model sent — built before the call, so
        returned on every path including the provider-exception path. `cap` comes
        back carrying the model's figure once there is one; on a failed call it
        is the cap as given, so the audit still records what range was offered.

        The model is shown the offered range, never the market range's own
        ceiling: it is not invited to recommend more than was claimed.

        Takes an `AdjusterBrief`, never the parsed claim or the verdict: this
        method cannot place in the instructions a value it was not handed.
        """
        # The summary was written by a model from the claimant's words, so it is
        # outside text at second hand: shown as a cleaned copy between marker lines.
        shown = shown_copy(brief.summary)
        log_removed(shown, agent="adjuster", text_name="summary", run_id=run_id)
        system_prompt = self._prompt_loader.system("adjuster")
        user_prompt = self._prompt_loader.user(
            "adjuster_template",
            claimed_amount=str(brief.claimed_amount),
            claim_summary=shown.text,
            marker=marker_for([shown.text], self._marker_maker),
            validator_covered=str(brief.covered),
            validator_confidence=f"{brief.confidence:.2f}",
            claim_type=market_range.claim_type,
            severity=market_range.severity,
            range_floor=str(cap.offered.floor),
            range_ceiling=str(cap.offered.ceiling),
        )
        request = CapturedRequest(
            system=system_prompt,
            user=user_prompt,
            model=self._settings.llm.model_for("adjuster"),
        )
        correlation_id = _new_correlation_id()
        t0 = time.perf_counter()
        try:
            response = self._provider.complete(
                system=system_prompt,
                user=user_prompt,
                model=request.model,
                max_tokens=self._settings.llm.adjuster_max_tokens,
                temperature=self._settings.llm.adjuster_temperature,
                correlation_id=correlation_id,
                agent="adjuster",
                step=_AUDIT_STEP_NAME,
                response_format="json",
                timeout_s=self._settings.llm.request_timeout_s,
            )
        except LLMProviderError as exc:
            return None, None, cap, exc, int((time.perf_counter() - t0) * 1000), request

        try:
            output, settled = _parse_output(response.text, market_range, cap)
        except ValueError as exc:
            return response, None, cap, exc, int((time.perf_counter() - t0) * 1000), request
        return response, output, settled, None, int((time.perf_counter() - t0) * 1000), request

    def _write_audit(
        self,
        *,
        conn: psycopg.Connection,
        correlation_id: UUID,
        claim_id: UUID,
        parsed_claim: DocParserOutput,
        validator_verdict: ValidatorVerdict,
        market_range: MarketRange,
        cap: ClaimedCap,
        response: ProviderResponse | None,
        output: AdjusterOutput | None,
        latency_ms: int,
        error: BaseException | None,
        demo_fixture: bool = False,
        request: CapturedRequest | None = None,
    ) -> None:
        payload = _build_audit_payload(
            claim_id=claim_id,
            parsed_claim=parsed_claim,
            validator_verdict=validator_verdict,
            market_range=market_range,
            cap=cap,
            response=response,
            output=output,
            latency_ms=latency_ms,
            error=error,
            demo_fixture=demo_fixture,
            provider_label=self._provider.vendor,
            request=request,
        )
        event = AuditEvent(
            correlation_id=correlation_id,
            claim_id=claim_id,
            agent="adjuster",
            step=_AUDIT_STEP_NAME,
            payload=payload,
            created_at=datetime.now(UTC),
        )
        AuditWriter(conn).append(event)

    def _default_connection_factory(
        self,
    ) -> AbstractContextManager[psycopg.Connection]:
        return open_connection(self._settings)


# --------------------------------------------------------------------------- #
# Module helpers
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class AdjusterBrief:
    """
    Everything about the claim and the verdict that the Adjuster's model is shown.

    Least data, made structural: the instructions are written from this value
    alone, so a field that is not here has no path to the model. The claimant's
    name, the jurisdiction, the date of loss, the Validator's reasoning and its
    policy basis are deliberately absent — none bears on a settlement figure.
    Adding a field here is a decision about what a model may be influenced
    through; a test pins the field list so it cannot happen by accident.
    """

    claimed_amount: Decimal
    summary: str
    covered: bool
    confidence: float


def _brief_from(parsed_claim: DocParserOutput, verdict: ValidatorVerdict) -> AdjusterBrief:
    """Select, from the full parsed claim and verdict, what the Adjuster's task needs."""
    return AdjusterBrief(
        claimed_amount=parsed_claim.claimed_amount,
        summary=parsed_claim.narrative_summary,
        covered=verdict.covered,
        confidence=verdict.confidence,
    )


def _refuse_not_covered(verdict: ValidatorVerdict) -> None:
    """Raise `VerdictNotCovered` unless the Validator ruled the loss covered."""
    if not verdict.covered:
        raise VerdictNotCovered()


def offered_range(market_range: MarketRange, amount_claimed: Decimal) -> MarketRange:
    """
    The range the model is shown: the market range, never above the amount claimed.

    The ceiling is lowered to the amount claimed. When the amount claimed is
    below the market floor (an ordinary small claim that happens to sit under
    its band's floor), floor and ceiling both become the amount claimed: the
    range is that single figure, and the model is still asked for its reasoning
    and confidence. An amount above the market ceiling leaves the range as it is.
    """
    ceiling = min(market_range.ceiling, amount_claimed)
    return market_range.model_copy(
        update={"floor": min(market_range.floor, ceiling), "ceiling": ceiling}
    )


def _apply_claimed_cap(
    output: AdjusterOutput, market_range: MarketRange, cap: ClaimedCap
) -> tuple[AdjusterOutput, ClaimedCap]:
    """
    Range-check a figure, then hold it at the amount claimed if it is above it.

    The one place a figure becomes a settlement, used for a model's answer and
    for the demonstration fixture alike, so no path can produce a settlement
    above the amount claimed.

    Order matters. First the check that was always here: a figure below the
    offered floor or above the market table's own ceiling is rejected outright —
    the model ignored its instructions, and no figure of its is used. Only a
    figure that passes — above the amount claimed yet still a plausible market
    value — is held. The hold replaces the settlement on record and nothing
    else: the model's figure travels back in the returned cap for the audit row,
    and its reasoning is left exactly as written.
    """
    figure = output.recommended_settlement
    if figure < cap.offered.floor or figure > market_range.ceiling:
        raise ValueError(
            "Adjuster: model recommended_settlement falls outside the "
            f"market range [{cap.offered.floor}, {market_range.ceiling}] "
            f"for ({market_range.claim_type}, {market_range.severity}); "
            f"got {figure} — refusing to silently clamp"
        )
    if figure <= cap.amount_claimed:
        return output, replace(cap, model_figure=figure)
    held = output.model_copy(update={"recommended_settlement": cap.amount_claimed})
    return held, replace(cap, model_figure=figure, held=True)


def _parse_output(
    response_text: str, market_range: MarketRange, cap: ClaimedCap
) -> tuple[AdjusterOutput, ClaimedCap]:
    """
    Pull an `AdjusterOutput` out of the model's text response, enforce the
    range and apply the cap at the amount claimed.

    Failure modes, surfaced as `ValueError` with diagnostic context:
      - No `{...}` block.
      - Non-JSON.
      - Non-object JSON.
      - Pydantic validation failure (negative amount, bad
        confidence, oversized reasoning).
      - Settlement value below the offered floor or above the market ceiling.

    No silent clamping. A model that returns out-of-bounds is a hard
    failure the audit log records; a figure above the amount claimed is held
    and returned with the model's own figure in the cap (see
    `_apply_claimed_cap`).
    """
    raw = _extract_json_block(response_text, agent_name="Adjuster")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        excerpt_text = response_text[:500]
        raise ValueError(
            "Adjuster: model response is not valid JSON; "
            f"error={exc} excerpt={excerpt_text!r}"
        ) from exc

    if not isinstance(parsed, dict):
        raise ValueError(
            "Adjuster: model response JSON is not an object; "
            f"got type={type(parsed).__name__}"
        )

    try:
        output = AdjusterOutput.model_validate(parsed)
    except PydanticValidationError as exc:
        raise ValueError(
            "Adjuster: model response failed schema validation; "
            f"errors={exc.errors()} parsed={parsed!r}"
        ) from exc

    return _apply_claimed_cap(output, market_range, cap)


def _llm_call_block(
    response: ProviderResponse | None,
    latency_ms: int,
    demo_fixture: bool,
    request: CapturedRequest | None,
    provider_label: str,
) -> dict[str, Any]:
    """Build the audit `llm_call` block, truthful about the demo-fixture path.

    The literal `prompt` (Phase 8.3) and `requested_model` (Phase 8.5.3) are attached
    when a request was sent. The demo-fixture path passes `request=None`, so its
    block carries neither key — there was no model call to capture from.
    """
    if demo_fixture:
        return {
            "provider": _DEMO_FIXTURE_PROVIDER,
            "note": "no model call; deterministic demo fixture",
            "latency_ms": latency_ms,
        }
    if response is not None:
        return attach_request(
            {
                "provider": provider_label,
                "model": response.model,
                "prompt_tokens": response.prompt_tokens,
                "completion_tokens": response.completion_tokens,
                "latency_ms": latency_ms,
            },
            request,
        )
    return attach_request({"provider": provider_label, "latency_ms": latency_ms}, request)


def _load_fixture_output(path: Path) -> AdjusterOutput:
    """
    Load a demo-fixture file into a validated `AdjusterOutput`. Fail-closed.

    Keys prefixed with `_` (the JSON-comment convention used in the fixture) are
    stripped before strict validation. Any failure — missing file, non-JSON,
    non-object, or a body that does not satisfy `AdjusterOutput` — raises
    `ValueError`; the caller never falls through to a live call on a bad fixture.
    """
    resolved = path.expanduser().resolve()
    if not resolved.is_file():
        raise ValueError(f"Adjuster: demo fixture not found at {resolved}")
    try:
        data = json.loads(resolved.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Adjuster: demo fixture is not valid JSON at {resolved}; error={exc}"
        ) from exc
    if not isinstance(data, dict):
        raise ValueError(
            f"Adjuster: demo fixture must be a JSON object at {resolved}; "
            f"got type={type(data).__name__}"
        )
    fields = {key: value for key, value in data.items() if not key.startswith("_")}
    try:
        return AdjusterOutput.model_validate(fields)
    except PydanticValidationError as exc:
        raise ValueError(
            "Adjuster: demo fixture failed AdjusterOutput validation at "
            f"{resolved}; errors={exc.errors()}"
        ) from exc


def _build_audit_payload(
    *,
    claim_id: UUID,
    parsed_claim: DocParserOutput,
    validator_verdict: ValidatorVerdict,
    market_range: MarketRange,
    cap: ClaimedCap,
    response: ProviderResponse | None,
    output: AdjusterOutput | None,
    latency_ms: int,
    error: BaseException | None,
    provider_label: str,
    demo_fixture: bool = False,
    request: CapturedRequest | None = None,
) -> dict[str, Any]:
    """Assemble the locked adjuster-step audit payload.

    `provider_label` is the provider the agent actually holds
    (`self._provider.vendor`). Before Phase 8.6 it was hardcoded to `"mistral"`,
    which would have mislabelled every Haiku-backed settlement; the Phase 5
    truthful-provider rule now covers every agent.

    `demo_fixture` is True when the output came from the deterministic demo
    fixture rather than a model call (Phase 7). It is recorded at the top level
    and the `llm_call` block reports no model call, so the trail is truthful about
    the source — the demo affordance is auditable, not hidden.

    `request` carries the literal prompt (Phase 8.3) and requested model (Phase
    8.5.3) sent to the model; both are attached to the `llm_call` block on the live
    path and absent on the demo-fixture path.

    `cap` becomes the top-level `claimed_cap` block (Prompt 37), present on every
    row: the amount claimed, the range offered to the model, the model's own
    figure and whether it was held. `output.recommended_settlement` is the
    settlement on record — the held figure when `held` is true. `market_data`
    keeps the market table's own floor and ceiling, unchanged in meaning.
    """
    # Decimal fields routed through `mode="json"` so the canonical
    # audit encoder (which refuses Decimal) sees only strings.
    validator_excerpt = {
        "covered": validator_verdict.covered,
        "confidence": validator_verdict.confidence,
        "policy_basis": validator_verdict.policy_basis,
        "reasoning_excerpt": _excerpt(
            validator_verdict.reasoning, _VALIDATOR_REASONING_EXCERPT_CHARS
        ),
    }
    payload: dict[str, Any] = {
        "input": {
            "claim_id": str(claim_id),
            "parsed_claim_excerpt": parsed_claim.model_dump(mode="json"),
            "validator_verdict_excerpt": validator_excerpt,
        },
        "market_data": {
            "claim_type": market_range.claim_type,
            "severity": market_range.severity,
            "floor": str(market_range.floor),
            "ceiling": str(market_range.ceiling),
        },
        "claimed_cap": cap.audit_block(),
        "demo_fixture": demo_fixture,
        "llm_call": _llm_call_block(
            response, latency_ms, demo_fixture, request, provider_label
        ),
        "output": (
            {
                # `mode="json"` converts Decimal -> string here too.
                "recommended_settlement": str(output.recommended_settlement),
                "confidence": output.confidence,
                # Full reasoning is stored so the audit log alone is sufficient to
                # reconstruct any past decision (Phase 5 runs reconstruction reads
                # this). `reasoning_excerpt` is retained for human triage at a
                # glance; `reasoning` is the authoritative, untruncated value
                # (bounded to 2000 chars by the model constraint).
                "reasoning": output.reasoning,
                "reasoning_excerpt": _excerpt(
                    output.reasoning, _REASONING_AUDIT_EXCERPT_CHARS
                ),
            }
            if output is not None
            else None
        ),
        "error": (
            {"type": type(error).__name__, "message": str(error)}
            if error is not None
            else None
        ),
    }
    return payload
