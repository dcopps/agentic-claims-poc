"""
Settings model — single source of truth for runtime configuration.

Strategy: defaults live in the Pydantic models below. A YAML overlay (loaded
from `backend/settings.yaml` if present) supplies environment-specific
overrides. Environment variables override both, with four named aliases
(`DATABASE_URL`, `ANTHROPIC_API_KEY`, `MISTRAL_API_KEY`,
`APPLICATIONINSIGHTS_CONNECTION_STRING`) propagated into
their nested sub-model fields ahead of the standard nested-form syntax
(`DATABASE__URL` etc.) — the named aliases keep deployment configuration
ergonomic. CLI flags will layer on top in later phases when there's a CLI
to attach them to.

Phase 0 introduced the flat surface (`app_name`, `environment`, `api_host`,
`api_port`, `log_level`, `cors_allowed_origins`). Phase 1 hangs five
sub-models off `Settings`: `database`, `llm`, `embedding`, `langfuse`,
`escalation`. Their consumers arrive in later phases; the field set here
is exactly what's needed to declare the connection / model identifier.
Per-call parameters (temperature, max_tokens, etc.) are deferred until the
LLM Gateway needs them in Phase 2.
"""

from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

import yaml
from dotenv import dotenv_values
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

# Per-call defaults for the Validator agent. Low temperature keeps the
# coverage decision deterministic across runs; max_tokens is generous
# enough for the JSON verdict plus reasoning paragraph without inviting
# rambling output. Both are configurable via settings.yaml / env.
_DEFAULT_VALIDATOR_MAX_TOKENS = 1024
_DEFAULT_VALIDATOR_TEMPERATURE = 0.1
_DEFAULT_REQUEST_TIMEOUT_S = 60.0

# Per-call defaults for the Phase 3 agents.
#
# Doc-Parser: temperature=0.0 because field extraction must be
# deterministic — the same narrative twice should produce the same
# structured fields, full stop. max_tokens=512 fits a small JSON object
# with six short string/number fields plus a 500-char summary.
#
# Adjuster: temperature=0.2 leaves enough headroom for the model to
# choose a value within the range with a short justification, without
# encouraging the kind of creative reasoning that produces hallucinated
# citations. max_tokens=768 holds the JSON object plus a 2000-char
# reasoning paragraph. The deployed stacks override this to 0 through
# LLM__ADJUSTER_TEMPERATURE (Azure: infra/bicep/main.bicepparam; Render:
# a dashboard environment variable) so the scripted demo scenarios hand
# the Guardrail near-identical reasoning text from run to run (Phase
# 9.2.1). The committed default keeps the headroom for local work.
#
# Guardrail: temperature=0.0 — flagging is a discrimination task, not a
# generative one. max_tokens=512 holds a small flags list plus a
# 500-char summary.
_DEFAULT_DOC_PARSER_MAX_TOKENS = 512
_DEFAULT_DOC_PARSER_TEMPERATURE = 0.0
_DEFAULT_ADJUSTER_MAX_TOKENS = 768
_DEFAULT_ADJUSTER_TEMPERATURE = 0.2
_DEFAULT_GUARDRAIL_MAX_TOKENS = 512
_DEFAULT_GUARDRAIL_TEMPERATURE = 0.0

# Default location of the Adjuster's market-data lookup table. Static
# YAML keyed by (claim_type, severity); the loader at
# `backend/data/market_data.py` owns the schema.
_DEFAULT_MARKET_DATA_PATH = Path("backend/data/market_data.yaml")

# Pipeline event-bus defaults. The grace period is how long a per-correlation
# SSE queue lingers after its terminal event so a late subscriber still drains
# the whole run; 5 seconds comfortably covers a browser reconnect without
# leaking queues. The queue cap bounds memory per run — a pipeline emits ~12
# events, so 1000 is far above any real run and only guards a pathological loop.
_DEFAULT_EVENT_GRACE_PERIOD_S = 5.0
_DEFAULT_EVENT_QUEUE_MAXSIZE = 1000

# Default location of the replay variant registry. Declarative YAML registering
# named per-agent overrides (model / provider / prompt template); the loader at
# `backend/app/orchestrator/variant_registry.py` owns the schema.
_DEFAULT_VARIANTS_PATH = Path("backend/app/orchestrator/variants.yaml")

# Bounds for the APILogger's prompt/response excerpt budget. Below 100
# the excerpt is useless; above 20_000 we're effectively logging full
# bodies twice (the audit log already has the full content).
_MIN_LOG_EXCERPT_CHARS = 100
_MAX_LOG_EXCERPT_CHARS = 20_000
_DEFAULT_LOG_EXCERPT_CHARS = 2000

# Default location of the indexed policy excerpt. Mirrors the path used
# by `backend/data/index_policy.py` so retrieval is scoped to the same
# rows the indexer wrote.
_DEFAULT_POLICY_SOURCE_PATH = Path("backend/data/sample_policy.txt")

# Locate the YAML overlay relative to this file. The overlay sits next to
# `settings.py` so a developer who copies the template doesn't need to know
# where the resolution logic looks.
_SETTINGS_YAML_PATH = Path(__file__).parent / "settings.yaml"

# Locate `.env` at the repository root — two levels up from this file
# (`backend/settings.py` -> repo root). `.env` is gitignored; a missing
# file is a legitimate state and yields no overlay.
_DOTENV_PATH = Path(__file__).resolve().parent.parent / ".env"

# Maximum bytes we'll read from the YAML overlay before refusing. Defensive
# guard against accidentally pointing the path at a huge file.
_MAX_YAML_BYTES = 256 * 1024

# Pinned by the locked architectural decision: the embedding model is
# `BAAI/bge-small-en-v1.5`, which produces 384-dimensional vectors.
# Changing the dimension implies changing the model — a one-way door — so
# the validator below refuses any other value rather than letting a typo
# silently corrupt the index.
_LOCKED_EMBEDDING_DIMENSION = 384

# Locked enumeration of escalation hard rules. Listed once and reused
# as the default for the model field and as the Literal arguments below
# so divergence cannot creep in. The Literal values must match this
# tuple exactly.
HardRule = Literal[
    "guardrail_failed",
    "claim_type_watchlist",
    "claimant_watchlist",
    "cross_jurisdictional",
]

_DEFAULT_HARD_RULES: tuple[HardRule, ...] = (
    "guardrail_failed",
    "claim_type_watchlist",
    "claimant_watchlist",
    "cross_jurisdictional",
)

# Mapping from named env-var alias to the dotted nested-settings path the
# value should populate. Listed once so the propagation loop is data-driven
# and a future addition is a one-line change.
_NAMED_ENV_ALIASES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("DATABASE_URL", ("database", "url")),
    ("ANTHROPIC_API_KEY", ("llm", "anthropic", "api_key")),
    ("MISTRAL_API_KEY", ("llm", "mistral", "api_key")),
    # Application Insights publishes its connection string under this exact
    # name, and the Azure Container App sets it verbatim (Phase 9.2).
    ("APPLICATIONINSIGHTS_CONNECTION_STRING", ("telemetry", "connection_string")),
)

# The LLM vendors an agent can be routed to, and the four agents that sit behind
# the LLM Gateway. Declared here rather than imported from `backend/app` because
# the dependency runs the other way — application code imports settings.
LLMProviderName = Literal["anthropic", "mistral"]
_LLM_PROVIDER_NAMES: tuple[LLMProviderName, ...] = ("anthropic", "mistral")
AgentRole = Literal["doc_parser", "validator", "adjuster", "guardrail"]
_AGENT_ROLES: tuple[AgentRole, ...] = ("doc_parser", "validator", "adjuster", "guardrail")


# --------------------------------------------------------------------------- #
# Sub-models
# --------------------------------------------------------------------------- #


class DatabaseSettings(BaseModel):
    """
    Postgres connection parameters for the prototype's single database.

    `url` carries the full connection string — including the password — and
    is the only field with no default. Instantiation fails fast if it's
    absent so a misconfigured environment surfaces at startup rather than
    silently falling back to a fake URL the agents would later trip on.
    """

    model_config = ConfigDict(extra="forbid")

    url: SecretStr
    min_pool_size: int = Field(default=1, ge=0)
    max_pool_size: int = Field(default=5, ge=1)
    statement_timeout_ms: int = Field(default=30_000, ge=0)
    echo_sql: bool = False

    @field_validator("url")
    @classmethod
    def _validate_scheme(cls, v: SecretStr) -> SecretStr:
        # Reject anything that isn't a Postgres URL up-front. A typo
        # ("postgrss://...") would otherwise propagate to the connection
        # layer and surface as an opaque driver error.
        scheme = v.get_secret_value().split("://", 1)[0]
        if scheme not in {"postgresql", "postgres"}:
            raise ValueError(
                "DatabaseSettings.url must use postgresql:// or postgres:// scheme; "
                f"got scheme={scheme!r}"
            )
        return v


class AnthropicSettings(BaseModel):
    """
    Anthropic provider configuration — the model each agent requests when its
    provider selector (`LLMSettings.<agent>_provider`) is `anthropic`.

    `api_key` is optional here; the provider factory re-asserts presence when
    an Anthropic provider is actually constructed.

    Phase 8.6: the Validator and Adjuster default to Claude Haiku, because
    Mistral withdrew Mistral Large from its Free tier. The production target
    (Mistral Large, LoRA adapter for the Adjuster) is unchanged; the Mistral ids
    remain in `MistralProviderSettings` for the `v1_mistral` variant.
    """

    model_config = ConfigDict(extra="forbid")

    api_key: SecretStr | None = None
    orchestrator_model: str = "claude-sonnet-4-6"
    doc_parser_model: str = "claude-haiku-4-5-20251001"
    validator_model: str = "claude-haiku-4-5-20251001"
    adjuster_model: str = "claude-haiku-4-5-20251001"
    guardrail_model: str = "claude-haiku-4-5-20251001"


class MistralProviderSettings(BaseModel):
    """
    Mistral provider configuration — the model each agent requests when its
    provider selector is `mistral`. See `AnthropicSettings`.

    `doc_parser_model` and `guardrail_model` have no default: routing those
    agents to Mistral is structurally possible but unverified, so a deployment
    must name the model explicitly. `LLMSettings` refuses a `mistral` selector
    whose model is unset rather than guessing one.
    """

    model_config = ConfigDict(extra="forbid")

    api_key: SecretStr | None = None
    doc_parser_model: str | None = None
    guardrail_model: str | None = None
    # Pinned to a dated release, never the `-latest` alias. Mistral re-points
    # aliases server-side without notice: in Phase 8.5.2 `mistral-large-latest`
    # moved to a paid-tier release and every Validator call failed with a 403
    # `tier_not_allowed`. A pinned version also keeps the audit log's
    # `llm_call.model` truthful — an alias never records which model answered.
    # Move the pin forward deliberately (see docs/BACKLOG.md, "Re-enable
    # Mistral as default"); do not revert it to an alias.
    validator_model: str = "mistral-large-2512"
    adjuster_model: str = "mistral-large-2512"


class LLMSettings(BaseModel):
    """
    Top-level LLM block. Holds one provider sub-block per vendor plus
    the per-call defaults the Gateway hands to every provider.

    `pricing` is the optional rate table the APILogger consults to fill
    `cost_usd`. Keys are model identifiers; values are
    `(input_per_million_tokens, output_per_million_tokens)` in USD. Left
    empty by default — `cost_usd` is null when no rate is configured,
    which is preferable to silently emitting incorrect numbers. Populate
    when the demo's pricing story matters (recommended Phase 6 polish).
    """

    model_config = ConfigDict(extra="forbid")

    anthropic: AnthropicSettings = Field(default_factory=AnthropicSettings)
    mistral: MistralProviderSettings = Field(default_factory=MistralProviderSettings)

    # Per-agent provider selectors (Phase 8.6). Every agent sits behind the same
    # LLM Gateway, so every agent gets a selector — including the two whose
    # default never changed. The selected provider block supplies the model id
    # (`model_for`). Only two combinations are verified: all-Anthropic (the
    # default) and Validator + Adjuster on Mistral (the `v1_mistral` variant).
    # An unknown value is rejected by the Literal at load time — no fallback.
    doc_parser_provider: LLMProviderName = "anthropic"
    validator_provider: LLMProviderName = "anthropic"
    adjuster_provider: LLMProviderName = "anthropic"
    guardrail_provider: LLMProviderName = "anthropic"

    # Per-call defaults. The Gateway hands these to every provider unless
    # a caller overrides them. Bounds are tight enough that a typo
    # ("temprature: 5") is rejected at config time.
    validator_max_tokens: int = Field(default=_DEFAULT_VALIDATOR_MAX_TOKENS, ge=1, le=8192)
    validator_temperature: float = Field(
        default=_DEFAULT_VALIDATOR_TEMPERATURE, ge=0.0, le=1.0
    )
    doc_parser_max_tokens: int = Field(default=_DEFAULT_DOC_PARSER_MAX_TOKENS, ge=1, le=8192)
    doc_parser_temperature: float = Field(
        default=_DEFAULT_DOC_PARSER_TEMPERATURE, ge=0.0, le=1.0
    )
    adjuster_max_tokens: int = Field(default=_DEFAULT_ADJUSTER_MAX_TOKENS, ge=1, le=8192)
    adjuster_temperature: float = Field(
        default=_DEFAULT_ADJUSTER_TEMPERATURE, ge=0.0, le=1.0
    )
    guardrail_max_tokens: int = Field(default=_DEFAULT_GUARDRAIL_MAX_TOKENS, ge=1, le=8192)
    guardrail_temperature: float = Field(
        default=_DEFAULT_GUARDRAIL_TEMPERATURE, ge=0.0, le=1.0
    )
    request_timeout_s: float = Field(
        default=_DEFAULT_REQUEST_TIMEOUT_S, ge=1.0, le=600.0
    )

    # Optional pricing table. Decimal so float drift on six-figure
    # token counts can't silently corrupt the cost field. Default empty.
    pricing: dict[str, tuple[Decimal, Decimal]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _require_model_for_every_selected_provider(self) -> LLMSettings:
        # Refuse at startup, not at the first pipeline run: a selector pointing
        # at a provider block with no model for that agent can never make a
        # valid call, so the misconfiguration must surface before serving.
        for agent in _AGENT_ROLES:
            self.model_for(agent)
        return self

    def provider_for(self, agent: AgentRole) -> LLMProviderName:
        """The provider the given agent is routed to, per its selector."""
        provider = self._selectors()[_require_known_agent(agent)]
        # The Literal guards load time only; a variant mutates a deep copy
        # without validation, so re-assert rather than let an unknown value
        # silently resolve against the Mistral block.
        if provider not in _LLM_PROVIDER_NAMES:
            raise ValueError(
                f"LLMSettings: llm.{agent}_provider must be one of "
                f"{list(_LLM_PROVIDER_NAMES)}; got {provider!r}"
            )
        return provider

    def model_for(self, agent: AgentRole) -> str:
        """
        The model id the given agent requests: the selected provider block's
        model for that agent.

        The agent and the provider wiring both resolve through this settings
        object, so the provider an agent holds and the model it requests agree
        by construction. Re-checked on every call, not only at load: a variant's
        deep copy is mutated without re-running validation.
        """
        provider = self.provider_for(agent)
        model = self._models_in_block(provider)[agent]
        if model is None or not model.strip():
            raise ValueError(
                f"LLMSettings: llm.{agent}_provider is {provider!r} but "
                f"llm.{provider}.{agent}_model is not set (got {model!r}); "
                f"set the model explicitly or select a different provider"
            )
        return model

    def _selectors(self) -> dict[AgentRole, LLMProviderName]:
        return {
            "doc_parser": self.doc_parser_provider,
            "validator": self.validator_provider,
            "adjuster": self.adjuster_provider,
            "guardrail": self.guardrail_provider,
        }

    def _models_in_block(self, provider: LLMProviderName) -> dict[AgentRole, str | None]:
        # Explicit per-block mapping rather than getattr string-building, so a
        # renamed field is a type error instead of a runtime AttributeError.
        if provider == "anthropic":
            anthropic = self.anthropic
            return {
                "doc_parser": anthropic.doc_parser_model,
                "validator": anthropic.validator_model,
                "adjuster": anthropic.adjuster_model,
                "guardrail": anthropic.guardrail_model,
            }
        mistral = self.mistral
        return {
            "doc_parser": mistral.doc_parser_model,
            "validator": mistral.validator_model,
            "adjuster": mistral.adjuster_model,
            "guardrail": mistral.guardrail_model,
        }


class LoggingSettings(BaseModel):
    """
    Structured-log surface for the APILogger.

    The logger writes one JSON record per LLM call. `api_log_enabled`
    gates the whole subsystem (off => silent). `api_log_excerpt_chars`
    caps the prompt/response excerpts so a noisy call does not flood
    the log; the full content already lives in the audit vault.
    `api_log_path` is an optional sidecar file the logger also writes
    to — useful in local development for grepping records without
    scrolling the server log. None means stdout-only.
    """

    model_config = ConfigDict(extra="forbid")

    api_log_enabled: bool = True
    api_log_excerpt_chars: int = Field(
        default=_DEFAULT_LOG_EXCERPT_CHARS,
        ge=_MIN_LOG_EXCERPT_CHARS,
        le=_MAX_LOG_EXCERPT_CHARS,
    )
    api_log_path: Path | None = None


class RetrievalSettings(BaseModel):
    """
    RAG retrieval parameters for the Validator.

    `policy_source_path` filters `policy_chunks` by the row's
    `source_path` column so retrieval is scoped to the corpus the
    indexer wrote. `top_k` defaults to 3 to match the diagram's
    "Cosine similarity search (top 3)" step — overrideable for tuning.
    """

    model_config = ConfigDict(extra="forbid")

    policy_source_path: Path = _DEFAULT_POLICY_SOURCE_PATH
    top_k: int = Field(default=3, ge=1, le=20)


class EmbeddingSettings(BaseModel):
    """
    Embedding model configuration.

    The model name and dimension are interlocked: `bge-small-en-v1.5`
    produces 384-dimensional vectors and the pgvector column is declared
    `VECTOR(384)`. Drifting one without the other yields a silent
    retrieval failure (zeros in the vector, garbage cosine scores). The
    dimension validator pins the value so a typo cannot land in
    `settings.yaml` and corrupt the index.
    """

    model_config = ConfigDict(extra="forbid")

    model_name: str = "BAAI/bge-small-en-v1.5"
    dimension: int = _LOCKED_EMBEDDING_DIMENSION
    normalise_embeddings: bool = True
    batch_size: int = Field(default=32, ge=1)

    @field_validator("dimension")
    @classmethod
    def _pin_to_locked_dimension(cls, v: int) -> int:
        if v != _LOCKED_EMBEDDING_DIMENSION:
            raise ValueError(
                "EmbeddingSettings.dimension is locked to "
                f"{_LOCKED_EMBEDDING_DIMENSION} by the chosen model "
                "(BAAI/bge-small-en-v1.5). Change the model first if you "
                f"need a different dimension; got {v}."
            )
        return v


class LangfuseSettings(BaseModel):
    """
    Langfuse observability configuration.

    Disabled in Phase 1 because no traces are emitted yet. When enabled,
    both keys must be present — half a credential pair would silently fail
    to authenticate, so the validator refuses the configuration up-front.
    """

    model_config = ConfigDict(extra="forbid")

    enabled: bool = False
    public_key: SecretStr | None = None
    secret_key: SecretStr | None = None
    host: str = "https://cloud.langfuse.com"

    @model_validator(mode="after")
    def _require_keys_when_enabled(self) -> LangfuseSettings:
        if self.enabled and (self.public_key is None or self.secret_key is None):
            raise ValueError(
                "LangfuseSettings.enabled is True but credentials are incomplete: "
                f"public_key set={self.public_key is not None}, "
                f"secret_key set={self.secret_key is not None}. "
                "Either set both or set enabled=False."
            )
        return self


class TelemetrySettings(BaseModel):
    """
    Azure Application Insights export (Phase 9.2).

    Strategy: the connection string is the single switch. Absent (local dev,
    Render, CI, pytest) nothing telemetry-related is imported, let alone
    started — see `backend/app/telemetry.py`. Present, the OpenTelemetry
    distro exports requests, exceptions, dependencies and logs to the
    component the string names. The shape check lives in the configurer,
    not here, so an unset value never trips validation.
    """

    model_config = ConfigDict(extra="forbid")

    connection_string: SecretStr | None = None


class MCPSettings(BaseModel):
    """
    The MCP endpoint (Phase 10): how an AI client reaches the audit trail.

    Strategy: the shared token is the single switch, as the telemetry
    connection string is for Application Insights. Unset, the `/mcp` route is
    never registered — there is no anonymous mode and no flag that creates
    one. Set, every request must present it as a bearer token before the MCP
    server sees anything. The value never appears in code, logs or the
    tool-call record; `token_label` is what the record names as the caller.
    """

    model_config = ConfigDict(extra="forbid")

    # MCP__SHARED_TOKEN. Whitespace-only is normalised to unset by the
    # validator below, so a blank deployment variable cannot mount the route.
    shared_token: SecretStr | None = None
    # Recorded as `caller` on every tool-call row — the token's name, never
    # its value. One label because the prototype has one shared token.
    token_label: str = Field(default="shared-token", min_length=1, max_length=60)
    # How many of the most recent tool-call records the activity feed replays
    # to a client on connect; 0 means live records only.
    activity_replay_count: int = Field(default=20, ge=0, le=500)

    @model_validator(mode="after")
    def _blank_token_is_unset(self) -> MCPSettings:
        # A deployment that sets MCP__SHARED_TOKEN="" has not configured a
        # token; treating it as one would mount an endpoint nobody can use.
        if self.shared_token is not None and not self.shared_token.get_secret_value().strip():
            self.shared_token = None
        return self


# The cap on model calls (Prompt 34). The numbers come from the measured cost
# of a run: 223 model calls cost under one US dollar, so a four-call run costs
# under $0.018, and 30 runs a day for a 31-day month cost under $16.74 — inside
# the $20 monthly limit set at the model provider.
_DEFAULT_DAILY_CEILING = 30
# Three scripted scenarios, a strict re-run and a probe make five: a visitor
# exploring does not meet this, a script does at once.
_DEFAULT_PER_CALLER_LIMIT = 5
_DEFAULT_PER_CALLER_PERIOD_S = 600
# No one caller may use more than this much of the day's ceiling, so a patient
# caller cannot spend the whole day's allowance alone.
_DEFAULT_PER_CALLER_DAILY_LIMIT = 12
# More proxies than this in front of the backend is a misconfiguration, and
# every extra hop trusted is one more header entry a caller could forge.
_MAX_TRUSTED_PROXY_HOPS = 5
_SECONDS_PER_DAY = 86_400


class RateLimitSettings(BaseModel):
    """
    The cap on model calls (Prompt 34): how many model-calling actions one
    caller, and everyone together, may start.

    Strategy: safe when nothing is set. The limits are on, at the numbers the
    cost arithmetic supports, and no forwarding header is trusted
    (`trusted_proxy_hops = 0`), so a deployment that receives the code and no
    configuration is limited more strictly than intended, never less. A limit
    of zero refuses every action. `enabled = false` is the one deliberate way
    to run without limits, and it never touches the database.
    """

    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    # Model-calling actions one caller may start in `per_caller_period_s`.
    per_caller_limit: int = Field(default=_DEFAULT_PER_CALLER_LIMIT, ge=0)
    per_caller_period_s: int = Field(
        default=_DEFAULT_PER_CALLER_PERIOD_S, ge=60, le=_SECONDS_PER_DAY
    )
    # Model-calling actions one caller may start in a UTC day.
    per_caller_daily_limit: int = Field(default=_DEFAULT_PER_CALLER_DAILY_LIMIT, ge=0)
    # Model-calling actions all callers together may start in a UTC day.
    daily_ceiling: int = Field(default=_DEFAULT_DAILY_CEILING, ge=0)
    # How many proxies stand in front of the backend. The caller's address is
    # the `X-Forwarded-For` entry this many places from the right; 0 ignores
    # the header and uses the connection's own peer address.
    trusted_proxy_hops: int = Field(default=0, ge=0, le=_MAX_TRUSTED_PROXY_HOPS)


class AdjusterSettings(BaseModel):
    """
    Adjuster-agent configuration.

    The Adjuster reads a static `(claim_type, severity)` market-data
    lookup table at runtime; the path is declared here so deployments
    can point it at an alternate file without code changes. The schema
    of the file itself is owned by `backend/data/market_data.py`.
    """

    model_config = ConfigDict(extra="forbid")

    market_data_path: Path = _DEFAULT_MARKET_DATA_PATH


class PipelineSettings(BaseModel):
    """
    Pipeline-orchestrator runtime parameters.

    These govern the in-process `PipelineEventBus` that fans pipeline progress
    events out to the SSE endpoint. `event_grace_period_s` is how long a
    per-correlation queue survives after its terminal event (so a late SSE
    subscriber still drains the full run); `event_queue_maxsize` bounds the
    events buffered per run. Both have tight ranges so a typo is rejected at
    config time rather than surfacing as a runtime surprise.
    """

    model_config = ConfigDict(extra="forbid")

    event_grace_period_s: float = Field(
        default=_DEFAULT_EVENT_GRACE_PERIOD_S, ge=0.0, le=120.0
    )
    event_queue_maxsize: int = Field(
        default=_DEFAULT_EVENT_QUEUE_MAXSIZE, ge=1, le=100_000
    )
    # Replay variant registry. Point this at an alternative file for a deployment
    # that ships a different variant set.
    variants_path: Path = _DEFAULT_VARIANTS_PATH


class EscalationSettings(BaseModel):
    """
    Escalation policy parameters.

    Mirrors the locked decisions in `CLAUDE.md`'s Architectural Decisions
    block exactly: hard rules are always-escalate categories, threshold
    rules trigger when monetary or confidence floors are breached.

    Phase 4 note: `policy.yaml` (located by `policy_path`) is the single
    authoritative source the `EscalationPolicy` engine evaluates. The numeric
    fields below (`auto_approve_ceiling`, `validator_confidence_floor`,
    `adjuster_confidence_floor`, `hard_rules`) are *superseded* by that file for
    rule evaluation and are retained only for interface stability; they ship
    with values identical to `policy.yaml` so there is no divergence.

    Decimal is used for `auto_approve_ceiling` so monetary comparisons are
    exact — float drift at six-figure values is a real, documented risk.
    """

    model_config = ConfigDict(extra="forbid")

    auto_approve_ceiling: Decimal = Decimal("250000")
    validator_confidence_floor: float = Field(default=0.65, ge=0.0, le=1.0)
    adjuster_confidence_floor: float = Field(default=0.75, ge=0.0, le=1.0)
    hard_rules: list[HardRule] = Field(
        default_factory=lambda: list(_DEFAULT_HARD_RULES)
    )
    policy_path: Path = Path("backend/app/escalation/policy.yaml")


# --------------------------------------------------------------------------- #
# Top-level settings
# --------------------------------------------------------------------------- #


# The root logging level `backend.app.logging.setup.configure_logging` applies
# at start-up (0.10.0.2; the field existed from Phase 0 but was never read).
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class Settings(BaseSettings):
    """Runtime configuration for the backend."""

    model_config = SettingsConfigDict(
        env_file=None,  # we handle .env manually below to control precedence
        env_nested_delimiter="__",
        extra="forbid",
    )

    # Flat fields (Phase 0 surface area; unchanged).
    app_name: str = Field(default="agentic-claims-poc")
    environment: Literal["dev", "staging", "prod"] = Field(default="dev")
    api_host: str = Field(default="127.0.0.1")
    api_port: int = Field(default=8000, ge=1, le=65535)
    log_level: LogLevel = Field(default="INFO")
    cors_allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # Phase 1 sub-models.
    # `database` uses a default_factory that resolves `DATABASE_URL` from
    # the environment (or `.env`). Declaring a default keeps the type
    # system honest — `Settings()` is callable with no args — without
    # weakening the runtime requirement: a missing URL raises in the
    # factory before construction completes.
    database: DatabaseSettings = Field(default_factory=lambda: _resolve_database_settings())
    llm: LLMSettings = Field(default_factory=LLMSettings)
    embedding: EmbeddingSettings = Field(default_factory=EmbeddingSettings)
    langfuse: LangfuseSettings = Field(default_factory=LangfuseSettings)
    escalation: EscalationSettings = Field(default_factory=EscalationSettings)

    # Phase 2 sub-models.
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    retrieval: RetrievalSettings = Field(default_factory=RetrievalSettings)

    # Phase 3 sub-models.
    adjuster: AdjusterSettings = Field(default_factory=AdjusterSettings)

    # Phase 4 sub-models.
    pipeline: PipelineSettings = Field(default_factory=PipelineSettings)

    # Phase 9.2 sub-models.
    telemetry: TelemetrySettings = Field(default_factory=TelemetrySettings)

    # Phase 10 sub-models.
    mcp: MCPSettings = Field(default_factory=MCPSettings)

    # Prompt 34 sub-models.
    rate_limit: RateLimitSettings = Field(default_factory=RateLimitSettings)

    @model_validator(mode="before")
    @classmethod
    def _apply_overlays(cls, values: Any) -> Any:
        """
        Merge overlays into the values pydantic-settings has already built.

        Precedence (lowest → highest, last layer wins on conflict):
          1. `settings.yaml` overlay if present.
          2. Values pydantic-settings already collected (init kwargs and
             nested-form env vars like `DATABASE__URL`).
          3. Named env-var aliases (`DATABASE_URL`, `ANTHROPIC_API_KEY`,
             `MISTRAL_API_KEY`, `APPLICATIONINSIGHTS_CONNECTION_STRING`) —
             applied last so the ergonomic deployment
             form trumps the verbose nested form, per the documented rule.
        """
        # Pydantic also passes model instances when revalidating; pass through.
        if not isinstance(values, dict):
            return values

        yaml_overlay = _load_yaml_overrides(_SETTINGS_YAML_PATH)
        named_aliases = _collect_named_env_aliases()

        merged = _deep_merge(yaml_overlay, values)
        merged = _deep_merge(merged, named_aliases)
        return merged


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #


def _load_yaml_overrides(path: Path) -> dict[str, Any]:
    """
    Defensively load YAML overrides from `path`.

    Sanitise → validate → abort → execute:
      1. Sanitise: resolve to an absolute path.
      2. Validate: file exists, is readable, is below the size cap, parses
         as a YAML mapping.
      3. Abort: raise `ValueError` with diagnostic context on any failure.
         No silent fallback — if the file exists but is malformed, the
         caller must know.
      4. Execute: return the parsed mapping (empty dict if the file is
         absent — that's the documented "no overlay" state, not a failure).
    """
    resolved = path.expanduser().resolve()

    # Absent overlay is a legitimate state — defaults stand alone.
    if not resolved.exists():
        return {}

    if not resolved.is_file():
        raise ValueError(
            f"settings.yaml overlay path is not a regular file: {resolved}"
        )

    size = resolved.stat().st_size
    if size > _MAX_YAML_BYTES:
        raise ValueError(
            f"settings.yaml overlay too large: {size} bytes at {resolved} "
            f"(cap is {_MAX_YAML_BYTES} bytes — refusing to load)"
        )

    raw = resolved.read_text(encoding="utf-8")

    try:
        parsed = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        # Surface the parser error with the path so the failure is traceable
        # without re-running. Truncate the YAML body in the message; full
        # content remains in the file on disk.
        excerpt = raw[:500]
        raise ValueError(
            f"settings.yaml overlay at {resolved} is not valid YAML: "
            f"{exc} | first 500 chars: {excerpt!r}"
        ) from exc

    # An empty YAML file parses to None; treat as "no overlay".
    if parsed is None:
        return {}

    if not isinstance(parsed, dict):
        raise ValueError(
            f"settings.yaml overlay at {resolved} must parse to a mapping; "
            f"got {type(parsed).__name__}"
        )

    return parsed


def _resolve_database_settings() -> DatabaseSettings:
    """
    Build `DatabaseSettings` from `DATABASE_URL`.

    Reads from real `os.environ` first; falls back to `.env` if present.
    A missing or empty `DATABASE_URL` raises `ValueError` so misconfigured
    deployments fail at startup with a clear message rather than later
    on the first DB call.
    """
    aliases = _collect_named_env_aliases()
    db_block = aliases.get("database")
    url = db_block.get("url") if isinstance(db_block, dict) else None
    if not url:
        raise ValueError(
            "DATABASE_URL is required (set it in the environment or in .env "
            "at the repository root)"
        )
    return DatabaseSettings(url=url)


def _collect_named_env_aliases() -> dict[str, Any]:
    """
    Resolve the named env aliases (`DATABASE_URL`, `ANTHROPIC_API_KEY`,
    `MISTRAL_API_KEY`, `APPLICATIONINSIGHTS_CONNECTION_STRING`) into a
    nested overlay dict.

    Order of resolution per alias: real `os.environ` wins; if absent, fall
    back to a value from `.env` if that file exists. Missing aliases are
    skipped — the corresponding sub-model field then keeps its default
    (or fails its own required-field check, e.g. `DatabaseSettings.url`).
    """
    env_combined: dict[str, str] = {}
    if _DOTENV_PATH.exists():
        # `dotenv_values` parses without polluting `os.environ` — exactly
        # what we want, since real env vars must take precedence.
        env_combined.update(
            {k: v for k, v in dotenv_values(_DOTENV_PATH).items() if v is not None}
        )
    env_combined.update(os.environ)

    overlay: dict[str, Any] = {}
    for env_name, dotted_path in _NAMED_ENV_ALIASES:
        value = env_combined.get(env_name)
        if value is None or value == "":
            # Empty string is treated as "unset" deliberately — an empty
            # API key is never valid configuration, and it's a common
            # foot-gun in CI where missing secrets render as "".
            continue
        _set_nested(overlay, dotted_path, value)
    return overlay


def _require_known_agent(agent: str) -> AgentRole:
    """Refuse an agent name outside the four Gateway agents — a caller bug."""
    for role in _AGENT_ROLES:
        if agent == role:
            return role
    raise ValueError(
        f"LLMSettings: agent must be one of {list(_AGENT_ROLES)}; got {agent!r}"
    )


def _set_nested(target: dict[str, Any], path: tuple[str, ...], value: Any) -> None:
    """Assign `value` at the dotted-path leaf of `target`, creating dicts as needed."""
    cursor = target
    for key in path[:-1]:
        existing = cursor.get(key)
        if not isinstance(existing, dict):
            existing = {}
            cursor[key] = existing
        cursor = existing
    cursor[path[-1]] = value


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """
    Recursively merge `override` into `base`, returning a new dict.

    Dict-valued keys merge; every other type in `override` replaces the
    corresponding value in `base` outright. The merge is non-destructive
    on the inputs.
    """
    result = dict(base)
    for key, override_value in override.items():
        base_value = result.get(key)
        if isinstance(base_value, dict) and isinstance(override_value, dict):
            result[key] = _deep_merge(base_value, override_value)
        else:
            result[key] = override_value
    return result
