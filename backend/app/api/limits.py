"""
The HTTP edge of the cap on model calls (Prompt 34).

Two dependencies and one exception handler. The dependencies only *describe*
the request (which limiter, which caller); neither reserves anything, because
FastAPI resolves dependencies before it reports a malformed body, and a 422
must not cost the caller an action. The reservation is taken by the handler's
first statement.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from backend.app.limits import Caller, LimitRefusal, UsageLimiter, caller_from_request

_FORWARDED_FOR = "x-forwarded-for"


def get_usage_limiter(request: Request) -> UsageLimiter:
    limiter: UsageLimiter = request.app.state.usage_limiter
    return limiter


def get_caller(request: Request) -> Caller:
    """
    The caller of this request, from the forwarding header and the socket.

    The address is held in the returned object for the length of the request
    and is never logged or stored; see `limits/caller.py`.
    """
    hops: int = request.app.state.settings.rate_limit.trusted_proxy_hops
    peer = request.client.host if request.client is not None else None
    return caller_from_request(request.headers.getlist(_FORWARDED_FOR), peer, hops)


async def limit_refusal_handler(request: Request, exc: Exception) -> JSONResponse:
    """Turn a `LimitRefusal` into the 429 / 503 with `Retry-After` and the sentence."""
    # Registered for LimitRefusal only; anything else reaching here is a
    # wiring error and must surface as one rather than as a made-up refusal.
    if not isinstance(exc, LimitRefusal):
        raise exc
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers={"Retry-After": str(exc.retry_after_s)},
    )
