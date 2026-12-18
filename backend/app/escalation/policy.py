"""
Escalation policy engine.

The engine answers one question: must this claim go to a human? It loads a
declarative rule set from `policy.yaml` once at startup and evaluates it with OR
semantics — any single rule firing escalates, and every rule that fires is
recorded.

It is asked twice in a run. `evaluate_after_validator` is asked straight after
the Validator and applies the rules whose inputs exist by then; if a rule marked
`when: after_validator` fires, the run ends there and the Adjuster and Guardrail
are never called. `evaluate` is asked after the Guardrail and applies every
rule. Both go through the same per-rule code, so a rule means the same thing
wherever it is asked.

Two layers, deliberately separated:

  - **Load** (`load_from_yaml`) — all I/O and all schema validation happen here,
    once, at startup. A malformed policy fails loudly at load, never silently at
    the first request. The YAML is validated through `PolicyDocument`, whose
    Literal-typed fields reject an unknown rule name, an unknown threshold field,
    or an unknown comparator at parse time — no hand-rolled allow-list needed.
  - **Evaluate** (`evaluate`, `evaluate_after_validator`) — pure functions on
    typed inputs. No I/O, no clock, no randomness. Given the same inputs they
    return the same decision, which is what makes them cheap to unit-test
    exhaustively.

Fail-closed posture: if evaluating any individual rule raises — for instance a
future caller hands in a `PipelineState` built via `model_construct` with a hole
in it — the engine records a synthetic fired rule and escalates, rather than
letting the exception abort the pipeline or, worse, letting a gap read as "no
rule fired" and auto-approve.
"""

from __future__ import annotations

import logging
import operator
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Literal, TypeVar

import yaml
from pydantic import BaseModel, ConfigDict, model_validator
from pydantic import ValidationError as PydanticValidationError

from backend.app.agents.adjuster_models import AdjusterOutput
from backend.app.agents.doc_parser_models import DocParserOutput
from backend.app.agents.guardrail_models import GuardrailOutput
from backend.app.agents.validator_models import ValidatorVerdict
from backend.app.escalation.models import (
    EarlyEvaluation,
    EscalationDecision,
    FiredRule,
    PipelineState,
)

_logger = logging.getLogger(__name__)

_T = TypeVar("_T")

# Maximum bytes we will read from the policy file. The real file is well under
# a kilobyte; the cap guards against the path being pointed at something huge.
_MAX_POLICY_BYTES = 64 * 1024

# The recognised hard-rule names and the three recognised threshold fields.
# Expressed as Literals so the YAML schema validation rejects anything else at
# load — an unknown name is a configuration error, surfaced before the first
# request rather than swallowed at evaluation time.
_HardRuleName = Literal[
    "validator_not_covered",
    "guardrail_failed",
    "claim_type_watchlist",
    "claimant_watchlist",
    "cross_jurisdictional",
]
_ThresholdField = Literal[
    "adjuster_settlement",
    "validator_confidence",
    "adjuster_confidence",
]
_Comparator = Literal[">", "<", ">=", "<="]

# The point in a run at which a hard rule that fires ends it (see policy.yaml).
_When = Literal["after_validator", "after_guardrail"]

# Rules and threshold fields that read the Adjuster's or the Guardrail's output.
# They cannot be evaluated straight after the Validator, so the early evaluation
# leaves them for the full one. Everything not listed here reads only the parsed
# claim and the Validator's verdict.
_HARD_RULES_NEEDING_LATER_AGENTS = frozenset({"guardrail_failed"})
_FIELDS_NEEDING_LATER_AGENTS = frozenset({"adjuster_settlement", "adjuster_confidence"})


@dataclass(frozen=True)
class _Inputs:
    """
    What the rules read, at either evaluation.

    After the Guardrail all four outputs are present. Straight after the
    Validator the last two are None, and only rules that do not read them are
    evaluated. A rule that reaches for an output that is not there raises, and
    the per-rule guard turns that into a fail-closed escalation.
    """

    doc_parser_output: DocParserOutput
    validator_verdict: ValidatorVerdict
    adjuster_output: AdjusterOutput | None = None
    guardrail_output: GuardrailOutput | None = None


def _require(value: _T | None, what: str) -> _T:
    """Return `value`, or raise naming the missing output (caught fail-closed)."""
    if value is None:
        raise ValueError(f"EscalationPolicy: the {what} is not available at this evaluation")
    return value

# Comparator symbol -> the operator applied as `operator(observed, threshold)`.
# Decimal is used on both sides so six-figure monetary comparisons are exact.
_COMPARATORS: dict[str, Callable[[Decimal, Decimal], bool]] = {
    ">": operator.gt,
    "<": operator.lt,
    ">=": operator.ge,
    "<=": operator.le,
}

# Threshold field name -> accessor extracting its value from the state as a
# Decimal. Confidence floats are routed through `str` first so the Decimal
# carries the exact decimal the model emitted, not a binary-float approximation.
_FIELD_ACCESSORS: dict[str, Callable[[_Inputs], Decimal]] = {
    "adjuster_settlement": lambda s: _require(
        s.adjuster_output, "Adjuster's output"
    ).recommended_settlement,
    "validator_confidence": lambda s: Decimal(str(s.validator_verdict.confidence)),
    "adjuster_confidence": lambda s: Decimal(
        str(_require(s.adjuster_output, "Adjuster's output").confidence)
    ),
}


def _normalise(value: str) -> str:
    """Lower-case and strip so watchlist / marker matching is case-insensitive."""
    return value.strip().lower()


# --------------------------------------------------------------------------- #
# YAML schema (validated declaratively by Pydantic at load time)
# --------------------------------------------------------------------------- #


class _Watchlists(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_types: list[str] = []
    claimants: list[str] = []


class _HardRuleSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The Literal makes an unknown hard-rule name a load-time schema failure.
    name: _HardRuleName
    description: str
    when: _When = "after_guardrail"

    @model_validator(mode="after")
    def _early_rule_must_be_evaluable_early(self) -> _HardRuleSpec:
        # A rule marked to end the run after the Validator has to be decidable
        # there. Marking one that reads a later agent's output would make it fire
        # fail-closed on every run and send every claim to a person.
        if self.when == "after_validator" and self.name in _HARD_RULES_NEEDING_LATER_AGENTS:
            raise ValueError(
                f"hard rule {self.name!r} reads the output of an agent that runs after "
                "the Validator, so it cannot be marked when: after_validator"
            )
        return self


class _ThresholdRuleSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    # Literals reject an unknown field or comparator at load; `value` as Decimal
    # rejects an unparseable boundary at load.
    field: _ThresholdField
    comparator: _Comparator
    value: Decimal
    description: str


class PolicyDocument(BaseModel):
    """The validated shape of `policy.yaml`."""

    model_config = ConfigDict(extra="forbid")

    # Exactly the one rule-set version this code understands; any other number is
    # refused at load. The version is written into every escalation decision's
    # audit row, so a file and an engine that disagreed about it would make the
    # trail name a rule set that did not judge the run.
    version: Literal[2]
    watchlists: _Watchlists
    cross_jurisdictional_markers: list[str]
    hard_rules: list[_HardRuleSpec]
    threshold_rules: list[_ThresholdRuleSpec]


# --------------------------------------------------------------------------- #
# Engine
# --------------------------------------------------------------------------- #


class EscalationPolicy:
    """Evaluates a loaded policy, after the Validator and after the Guardrail."""

    def __init__(self, document: PolicyDocument) -> None:
        self._doc = document
        # Pre-normalise the watchlists and markers once so `evaluate` does no
        # string work beyond the per-claim comparison.
        self._claim_type_watch = frozenset(
            _normalise(x) for x in document.watchlists.claim_types
        )
        self._claimant_watch = frozenset(
            _normalise(x) for x in document.watchlists.claimants
        )
        self._markers = [_normalise(m) for m in document.cross_jurisdictional_markers]

    @classmethod
    def load_from_yaml(cls, path: Path) -> EscalationPolicy:
        """
        Load and validate the policy file. Sanitise -> validate -> abort ->
        execute: every failure raises `ValueError` with diagnostic context so a
        misconfigured policy is caught at startup, never at the first request.
        """
        resolved = path.expanduser().resolve()
        raw = _read_policy_text(resolved)
        try:
            parsed = yaml.safe_load(raw)
        except yaml.YAMLError as exc:
            raise ValueError(
                f"EscalationPolicy: policy file at {resolved} is not valid YAML; "
                f"error={exc} excerpt={raw[:500]!r}"
            ) from exc
        if not isinstance(parsed, dict):
            raise ValueError(
                "EscalationPolicy: policy file must parse to a mapping; "
                f"got type={type(parsed).__name__} at {resolved}"
            )
        try:
            document = PolicyDocument.model_validate(parsed)
        except PydanticValidationError as exc:
            raise ValueError(
                "EscalationPolicy: policy file failed schema validation; "
                f"errors={exc.errors()} path={resolved}"
            ) from exc
        return cls(document)

    @property
    def version(self) -> int:
        """The rule set's version, recorded in every escalation decision's audit row."""
        return self._doc.version

    def evaluate(self, state: PipelineState) -> EscalationDecision:
        """
        Apply every rule to the finished run and combine with OR semantics.

        Each rule is evaluated under a guard: a rule that raises (a holed state,
        a detector bug) escalates fail-closed rather than aborting the pipeline
        or being read as "did not fire". The fired list captures every rule that
        fired, in policy order. `validator_not_covered` is among them: the
        orchestrator ends such a run before it gets here, and the rule is applied
        here too so it holds wherever the engine is asked.
        """
        inputs = _Inputs(
            doc_parser_output=state.doc_parser_output,
            validator_verdict=state.validator_verdict,
            adjuster_output=state.adjuster_output,
            guardrail_output=state.guardrail_output,
        )
        return _decision(self._fired(inputs, early=False))

    def evaluate_after_validator(
        self, doc_parser_output: DocParserOutput, validator_verdict: ValidatorVerdict
    ) -> EarlyEvaluation:
        """
        Apply, straight after the Validator, the rules whose inputs exist by then.

        Rules that read the Adjuster's or the Guardrail's output are left for
        `evaluate`. The result names the first fired rule marked
        `when: after_validator`, if any: that rule ends the run. A rule that
        fires here without that mark (a watchlist, a low Validator confidence)
        is reported alongside and does not end the run; it fires again in the
        full evaluation. Same fail-closed guard as `evaluate`.
        """
        inputs = _Inputs(
            doc_parser_output=doc_parser_output, validator_verdict=validator_verdict
        )
        fired = self._fired(inputs, early=True)
        ending = {spec.name for spec in self._doc.hard_rules if spec.when == "after_validator"}
        ending_rule = next((rule.name for rule in fired if rule.name in ending), None)
        return EarlyEvaluation(decision=_decision(fired), ending_rule=ending_rule)

    def _fired(self, inputs: _Inputs, *, early: bool) -> list[FiredRule]:
        """Every rule that fires on `inputs`, in policy order."""
        fired: list[FiredRule] = []
        for hard in self._doc.hard_rules:
            if early and hard.name in _HARD_RULES_NEEDING_LATER_AGENTS:
                continue
            fired.extend(self._eval_hard(hard, inputs))
        for threshold in self._doc.threshold_rules:
            if early and threshold.field in _FIELDS_NEEDING_LATER_AGENTS:
                continue
            fired.extend(self._eval_threshold(threshold, inputs))
        return fired

    # ------------------------------------------------------------------ #
    # Per-rule evaluation. Each returns a 0-or-1-element list so `evaluate`
    # can `extend` uniformly, and each fails closed on an unexpected error.
    # ------------------------------------------------------------------ #

    def _eval_hard(
        self, spec: _HardRuleSpec, state: _Inputs
    ) -> list[FiredRule]:
        try:
            if not self._detect_hard(spec.name, state):
                return []
            return [
                FiredRule(name=spec.name, rule_type="hard", description=spec.description)
            ]
        except Exception as exc:  # noqa: BLE001 — fail-closed is the whole point
            return [_fail_closed_rule(spec.name, "hard", spec.description, exc)]

    def _eval_threshold(
        self, spec: _ThresholdRuleSpec, state: _Inputs
    ) -> list[FiredRule]:
        try:
            observed = _FIELD_ACCESSORS[spec.field](state)
            if not _COMPARATORS[spec.comparator](observed, spec.value):
                return []
            return [
                FiredRule(
                    name=spec.name,
                    rule_type="threshold",
                    description=spec.description,
                    observed_value=str(observed),
                )
            ]
        except Exception as exc:  # noqa: BLE001 — fail-closed is the whole point
            return [_fail_closed_rule(spec.name, "threshold", spec.description, exc)]

    def _detect_hard(self, name: str, state: _Inputs) -> bool:
        """Dispatch a hard rule to its detector. Returns True iff it fires."""
        if name == "validator_not_covered":
            return not state.validator_verdict.covered
        if name == "guardrail_failed":
            return not _require(state.guardrail_output, "Guardrail's output").passed
        if name == "claim_type_watchlist":
            return _normalise(state.doc_parser_output.claim_type) in self._claim_type_watch
        if name == "claimant_watchlist":
            claimant = _normalise(state.doc_parser_output.claimant_identifier)
            return claimant in self._claimant_watch
        if name == "cross_jurisdictional":
            jurisdiction = _normalise(state.doc_parser_output.jurisdiction)
            return any(marker in jurisdiction for marker in self._markers)
        # Unreachable: the Literal on `_HardRuleSpec.name` rejects unknown names
        # at load. Re-asserting here keeps the boundary honest if that changes.
        raise ValueError(f"EscalationPolicy: unrecognised hard rule name {name!r}")


# --------------------------------------------------------------------------- #
# Module helpers
# --------------------------------------------------------------------------- #


def _read_policy_text(resolved: Path) -> str:
    """Read the policy file with existence / type / size guards."""
    if not resolved.exists():
        raise ValueError(f"EscalationPolicy: policy file not found at {resolved}")
    if not resolved.is_file():
        raise ValueError(
            f"EscalationPolicy: policy path is not a regular file: {resolved}"
        )
    size = resolved.stat().st_size
    if size > _MAX_POLICY_BYTES:
        raise ValueError(
            f"EscalationPolicy: policy file too large: {size} bytes at {resolved} "
            f"(cap is {_MAX_POLICY_BYTES} bytes — refusing to load)"
        )
    return resolved.read_text(encoding="utf-8")


def _fail_closed_rule(
    name: str, rule_type: str, description: str, exc: Exception
) -> FiredRule:
    """
    Build the synthetic fired rule for a rule that could not be evaluated.

    A gap reached at evaluation time (e.g. a state field that is None) escalates
    to a human — the safe direction — and the gap is logged so the operator can
    diagnose it. `rule_type` is narrowed back to the Literal by construction.
    """
    _logger.warning(
        "EscalationPolicy: rule %r could not be evaluated (%s: %s); failing closed",
        name,
        type(exc).__name__,
        exc,
    )
    narrowed: Literal["hard", "threshold"] = (
        "threshold" if rule_type == "threshold" else "hard"
    )
    reason = f"could not be evaluated ({type(exc).__name__}); failing closed"
    return FiredRule(
        name=name,
        rule_type=narrowed,
        description=f"{description} — {reason}",
    )


def _decision(fired: list[FiredRule]) -> EscalationDecision:
    """Combine the fired rules with OR semantics into the engine's verdict."""
    return EscalationDecision(
        escalate=len(fired) > 0,
        fired_rules=fired,
        reasoning=_compose_reasoning(fired),
    )


def _compose_reasoning(fired: list[FiredRule]) -> str:
    """Compose a deterministic, human-readable summary of the decision."""
    if not fired:
        return "No escalation rules fired; claim is eligible for auto-settlement."
    names = ", ".join(rule.name for rule in fired)
    return f"Escalation required: {len(fired)} rule(s) fired ({names})."
