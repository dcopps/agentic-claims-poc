"""
Agent test bench API — invoke one agent on arbitrary input, out-of-band.

Each endpoint builds the agent (honouring an optional `?variant=`) and calls its
non-audit `probe` method: the agent runs its prompt → LLM → parse path and returns
the typed output plus LLM-call metadata. **No audit entry is written** and no claim
is touched — the test bench is for development and demo exploration, distinct from
production-shaped claim runs. The only side effects are the APILogger record that
`provider.complete` already emits and one action counted against the usage limits
(Prompt 34), which are checked before anything else: 429 when a limit is met.

Because these make real LLM calls, their happy-path tests are gated
(`RUN_LLM_E2E_TESTS=1`); the guard tests (malformed body → 422, unknown variant →
404) fail before any provider call and run in CI.

`GET /api/agents/{agent}/prompt?variant=` returns the externalised prompt source
(system + user) for an agent/variant, for the run-detail expand panel.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.app.agents._shared import ProbeMetadata
from backend.app.agents.adjuster import Adjuster, VerdictNotCovered
from backend.app.agents.adjuster_models import AdjusterOutput
from backend.app.agents.doc_parser import DocParser
from backend.app.agents.doc_parser_models import DocParserOutput
from backend.app.agents.guardrail import Guardrail
from backend.app.agents.guardrail_models import GuardrailOutput
from backend.app.agents.validator import Validator, default_embedder
from backend.app.agents.validator_models import RetrievedChunk, ValidatorVerdict
from backend.app.api.limits import get_caller, get_usage_limiter
from backend.app.api.pipeline import get_settings, get_variant_registry
from backend.app.claims import ClaimType
from backend.app.limits import Caller, UsageLimiter
from backend.app.llm import get_provider
from backend.app.llm.provider import LLMProvider
from backend.app.orchestrator.variant_factory import (
    _build_validator,
    resolve_validator_template,
    resolve_variant_settings,
)
from backend.app.orchestrator.variant_registry import (
    UnknownVariantError,
    VariantRegistry,
)
from backend.app.prompts import PromptLoader
from backend.settings import AgentRole, Settings

agents_test_router = APIRouter(prefix="/agents", tags=["agents"])

# Agent → its externalised system-prompt name and default user-template name.
_PROMPT_NAMES: dict[str, tuple[str, str]] = {
    "doc_parser": ("doc_parser", "doc_parser_template"),
    "validator": ("validator", "validator_template"),
    "adjuster": ("adjuster", "adjuster_template"),
    "guardrail": ("guardrail", "guardrail_template"),
}


# --------------------------------------------------------------------------- #
# Models
# --------------------------------------------------------------------------- #


class ProbeMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str
    latency_ms: int
    prompt_tokens: int
    completion_tokens: int


def _meta(probe: ProbeMetadata) -> ProbeMeta:
    return ProbeMeta(
        model=probe.model,
        latency_ms=probe.latency_ms,
        prompt_tokens=probe.prompt_tokens,
        completion_tokens=probe.completion_tokens,
    )


class DocParserTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    narrative: str = Field(min_length=1, max_length=5000)


class ValidatorTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    narrative: str = Field(min_length=1, max_length=5000)
    # Accepted for API-shape parity; the narrative-driven retrieval does not key
    # on claim_type, so it is reserved (not consumed by the current probe).
    claim_type: ClaimType


class AdjusterTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doc_parser_output: DocParserOutput
    validator_verdict: ValidatorVerdict


class GuardrailTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    adjuster_output: AdjusterOutput
    retrieved_chunks: list[RetrievedChunk]


class DocParserTestResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    output: DocParserOutput
    meta: ProbeMeta


class ValidatorTestResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    output: ValidatorVerdict
    retrieved_chunks: list[RetrievedChunk]
    meta: ProbeMeta


class AdjusterTestResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    output: AdjusterOutput
    meta: ProbeMeta


class GuardrailTestResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    output: GuardrailOutput
    meta: ProbeMeta


class AgentPromptView(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent: str
    variant: str
    system: str
    user: str


# --------------------------------------------------------------------------- #
# Endpoints
# --------------------------------------------------------------------------- #

# Each of the four probes makes one paid model call, so each reserves one
# model-calling action as its first statement (Prompt 34) and confirms it
# immediately before the call. A probe refused first for another reason (an
# unknown variant) leaves the block unconfirmed, which gives the action back.


@agents_test_router.post("/test/doc-parser", response_model=DocParserTestResult)
def test_doc_parser(
    body: DocParserTestRequest,
    variant: str = "default",
    settings: Settings = Depends(get_settings),
    registry: VariantRegistry = Depends(get_variant_registry),
    limiter: UsageLimiter = Depends(get_usage_limiter),
    caller: Caller = Depends(get_caller),
) -> DocParserTestResult:
    with limiter.reserve(caller, "agents.test.doc_parser") as reservation:
        cfg = _variant_settings(settings, registry, variant)  # raises 404 on bad variant
        agent = DocParser.with_defaults(cfg, provider=_provider(settings, cfg, "doc_parser"))
        reservation.confirm()
        output, meta = agent.parse(body.narrative)
    return DocParserTestResult(output=output, meta=_meta(meta))


@agents_test_router.post("/test/validator", response_model=ValidatorTestResult)
def test_validator(
    body: ValidatorTestRequest,
    variant: str = "default",
    settings: Settings = Depends(get_settings),
    registry: VariantRegistry = Depends(get_variant_registry),
    limiter: UsageLimiter = Depends(get_usage_limiter),
    caller: Caller = Depends(get_caller),
) -> ValidatorTestResult:
    with limiter.reserve(caller, "agents.test.validator") as reservation:
        agent = _validator_for(settings, registry, variant)  # raises 404 on bad variant
        reservation.confirm()
        verdict, chunks, meta = agent.assess(body.narrative)
    return ValidatorTestResult(output=verdict, retrieved_chunks=chunks, meta=_meta(meta))


@agents_test_router.post("/test/adjuster", response_model=AdjusterTestResult)
def test_adjuster(
    body: AdjusterTestRequest,
    variant: str = "default",
    settings: Settings = Depends(get_settings),
    registry: VariantRegistry = Depends(get_variant_registry),
    limiter: UsageLimiter = Depends(get_usage_limiter),
    caller: Caller = Depends(get_caller),
) -> AdjusterTestResult:
    with limiter.reserve(caller, "agents.test.adjuster") as reservation:
        cfg = _variant_settings(settings, registry, variant)  # raises 404 on bad variant
        # A not-covered verdict is refused before a provider is built or any
        # model call made, so the refusal needs no provider key. Raised inside
        # the reservation and before it is confirmed, so the refused request
        # gives its action back, like a 404.
        if not body.validator_verdict.covered:
            raise HTTPException(status_code=409, detail=str(VerdictNotCovered()))
        agent = Adjuster.with_defaults(cfg, provider=_provider(settings, cfg, "adjuster"))
        reservation.confirm()
        output, meta = agent.estimate(body.doc_parser_output, body.validator_verdict)
    return AdjusterTestResult(output=output, meta=_meta(meta))


@agents_test_router.post("/test/guardrail", response_model=GuardrailTestResult)
def test_guardrail(
    body: GuardrailTestRequest,
    variant: str = "default",
    settings: Settings = Depends(get_settings),
    registry: VariantRegistry = Depends(get_variant_registry),
    limiter: UsageLimiter = Depends(get_usage_limiter),
    caller: Caller = Depends(get_caller),
) -> GuardrailTestResult:
    with limiter.reserve(caller, "agents.test.guardrail") as reservation:
        cfg = _variant_settings(settings, registry, variant)  # raises 404 on bad variant
        agent = Guardrail.with_defaults(cfg, provider=_provider(settings, cfg, "guardrail"))
        reservation.confirm()
        output, meta = agent.check(body.adjuster_output, body.retrieved_chunks)
    return GuardrailTestResult(output=output, meta=_meta(meta))


@agents_test_router.get("/{agent}/prompt", response_model=AgentPromptView)
def get_agent_prompt(
    agent: str,
    variant: str = "default",
    registry: VariantRegistry = Depends(get_variant_registry),
) -> AgentPromptView:
    """Return the externalised system + user prompt source for an agent/variant."""
    try:
        return load_agent_prompts(agent, variant, registry)
    except (UnknownAgentError, UnknownVariantError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


class UnknownAgentError(ValueError):
    """The agent name matches none of the four. The API maps this to 404."""


def load_agent_prompts(agent: str, variant: str, registry: VariantRegistry) -> AgentPromptView:
    """
    Read the externalised system + user prompt an agent runs under a variant.

    Shared by the API above and the MCP `get_agent_instructions` tool (Phase
    10). Sanitise (`-` → `_`), validate the agent and the variant, abort with
    the typed errors the callers map, then read both files through the loader.
    """
    normalised = agent.strip().replace("-", "_")
    names = _PROMPT_NAMES.get(normalised)
    if names is None:
        raise UnknownAgentError(
            f"unknown agent: {agent!r}; expected one of {sorted(_PROMPT_NAMES)}"
        )
    registry.resolve(variant)  # raises UnknownVariantError
    system_name, user_name = names
    user_template = _user_template_for(normalised, user_name, registry, variant)
    loader = PromptLoader()
    return AgentPromptView(
        agent=normalised,
        variant=variant,
        system=loader.raw("system", system_name),
        user=loader.raw("user", user_template),
    )


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _require_variant(registry: VariantRegistry, variant: str) -> None:
    try:
        registry.resolve(variant)
    except UnknownVariantError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _variant_settings(
    settings: Settings, registry: VariantRegistry, variant: str
) -> Settings:
    """Settings with the variant's provider/model overrides applied; 404 if unknown."""
    _require_variant(registry, variant)
    return resolve_variant_settings(settings, registry.resolve(variant))


def _provider(settings: Settings, cfg: Settings, agent: AgentRole) -> LLMProvider:
    # The selector is read from the variant-resolved copy; the provider is cached
    # on the shared settings (see `build_variant_orchestrator` for why).
    return get_provider(settings, cfg.llm.provider_for(agent))


def _validator_for(
    settings: Settings, registry: VariantRegistry, variant: str
) -> Validator:
    cfg = _variant_settings(settings, registry, variant)
    embedder: Callable[[str], np.ndarray] = default_embedder(settings)
    return _build_validator(
        settings=cfg,
        user_template_name=resolve_validator_template(registry.resolve(variant)),
        provider=_provider(settings, cfg, "validator"),
        embedder=embedder,
    )


def _user_template_for(
    agent: str, default_template: str, registry: VariantRegistry, variant: str
) -> str:
    # Only the validator's user template changes by variant.
    if agent == "validator":
        return resolve_validator_template(registry.resolve(variant))
    return default_template
