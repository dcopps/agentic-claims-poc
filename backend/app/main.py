"""
FastAPI application entry point.

`create_app()` is the single source of truth for app construction — used by
the module-level `app` (for Uvicorn) and by the test fixture (for an
isolated TestClient per test session). Everything that mutates the app
(routers, middleware, lifespan) goes through this factory; nothing is stitched
on elsewhere.

Telemetry (Phase 9.2) is configured first, before the app object exists, and
only when `Settings.telemetry.connection_string` is set — see `telemetry.py`.

The lifespan builds the cheap, always-available collaborators once at startup —
the escalation policy (which also fails fast on a malformed policy file) and the
in-process event bus — and stashes them on `app.state`. The orchestrator is
built lazily on the first pipeline request (see `api/pipeline.py`), because
wiring it loads the embedder, which is too heavy to pay at every startup.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import fastapi
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from backend.app.api import api_router
from backend.app.api.health import health_router
from backend.app.api.limits import limit_refusal_handler
from backend.app.escalation import EscalationPolicy
from backend.app.limits import LimitRefusal, UsageLimiter
from backend.app.logging.setup import configure_logging
from backend.app.mcp import ActivityBus, ToolCallRecorder, build_mcp_server, mount_mcp
from backend.app.orchestrator import PipelineEventBus
from backend.app.orchestrator.variant_registry import VariantRegistry
from backend.app.telemetry import configure_telemetry
from backend.settings import Settings


@asynccontextmanager
async def _lifespan(app: fastapi.FastAPI) -> AsyncIterator[None]:
    """Build startup collaborators and hang them off `app.state`."""
    cfg: Settings = app.state.settings
    # Load + validate the policy once. A malformed policy fails here, at
    # startup, rather than at the first request.
    app.state.policy = EscalationPolicy.load_from_yaml(cfg.escalation.policy_path)
    # Load + validate the variant registry once, alongside the policy.
    app.state.variant_registry = VariantRegistry.load_from_yaml(cfg.pipeline.variants_path)
    app.state.event_bus = PipelineEventBus(
        grace_period_s=cfg.pipeline.event_grace_period_s,
        queue_maxsize=cfg.pipeline.event_queue_maxsize,
    )
    # Built lazily on first pipeline request; see api/pipeline.get_orchestrator_factory.
    app.state.orchestrator = None
    # Phase 10: the tool-call feed and the recorder every MCP tool writes through.
    # Both exist whether or not `/mcp` is mounted, so the feed endpoint has one
    # shape on every deployment.
    app.state.activity_bus = ActivityBus(queue_maxsize=cfg.pipeline.event_queue_maxsize)
    app.state.mcp_recorder = ToolCallRecorder(settings=cfg, bus=app.state.activity_bus)
    # Prompt 34: remove earlier days' usage salts and counters. The limiter
    # itself is built in `create_app`, so it exists even where no lifespan runs.
    await run_in_threadpool(app.state.usage_limiter.clean_up)
    if app.state.mcp_mounted:
        # The SDK's session manager must run for the lifetime of the host app;
        # a mounted sub-application's own lifespan never runs ("the line
        # everyone forgets" in the SDK's words).
        async with app.state.mcp_server.session_manager.run():
            yield
    else:
        yield


def create_app(settings: Settings | None = None) -> fastapi.FastAPI:
    """Build a configured FastAPI instance.

    `settings` is injectable so tests can pin a known configuration without
    relying on env vars. Production callers pass nothing and get the
    defaults-plus-overlay-plus-env construction.
    """
    cfg = settings if settings is not None else Settings()

    # Before the FastAPI instance exists: the Azure Monitor distro instruments
    # FastAPI by rebinding the module attribute `fastapi.FastAPI` to an
    # instrumented subclass. A no-op (and import-free) call when no connection
    # string is set.
    configure_telemetry(cfg.telemetry)

    # Looked up through the module at call time, never via `from fastapi import
    # FastAPI`: that binding is taken at import, before the distro runs, and
    # would keep the uninstrumented class — every request would go unrecorded.
    app = fastapi.FastAPI(
        title=cfg.app_name,
        lifespan=_lifespan,
        # The root path stays empty so /health and /api/* are siblings rather
        # than nested — health probes don't need to know the API prefix.
    )
    # Stash settings so the lifespan and the pipeline dependencies resolve the
    # same configuration the app was built with.
    app.state.settings = cfg

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    _install_usage_limiter(app, cfg)
    app.include_router(health_router)
    app.include_router(api_router)

    # Phase 10: the MCP server is always built (the catalogue endpoint lists its
    # definitions); the `/mcp` route exists only when a shared token is set.
    app.state.mcp_server = build_mcp_server(app)
    app.state.mcp_mounted = mount_mcp(app, app.state.mcp_server, cfg)

    # After the MCP server is built: the SDK's own logging set-up runs there,
    # and with the telemetry distro's handler already on the root logger it is
    # a no-op, leaving the root at WARNING. This applies `log_level` for real
    # and gives the console a handler if nothing writes to it (0.10.0.2).
    configure_logging(cfg.log_level)

    return app


def _install_usage_limiter(app: fastapi.FastAPI, cfg: Settings) -> None:
    """
    The cap on model calls (Prompt 34). Every entry point that causes a model
    call reserves an action through this limiter before it does anything
    else; a refusal becomes the 429 / 503 through the handler registered here.
    Built at construction, not in the lifespan, so it exists wherever the app does.
    """
    app.state.usage_limiter = UsageLimiter(cfg)
    app.add_exception_handler(LimitRefusal, limit_refusal_handler)


# Module-level instance for `uv run uvicorn backend.app.main:app`.
app = create_app()
