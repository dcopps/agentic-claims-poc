"""
The cap on model calls (Prompt 34).

Every entry point that causes a paid model call reserves one action here
before it does anything else; see `limiter.py` for the mechanism and
`caller.py` for how a caller is identified without keeping the address.

Public surface:

  - `UsageLimiter`, `Reservation`, `reserved` — reserve, confirm or give back.
  - `LimitRefusal`, `LimitReached`, `LimitUnavailable` — the refusals.
  - `Caller`, `caller_from_request`, `labelled_caller` — who is asking.
"""

from backend.app.limits.caller import Caller, caller_from_request, labelled_caller
from backend.app.limits.limiter import (
    LimitReached,
    LimitRefusal,
    LimitUnavailable,
    Reservation,
    UsageLimiter,
    reserved,
)

__all__ = [
    "Caller",
    "LimitReached",
    "LimitRefusal",
    "LimitUnavailable",
    "Reservation",
    "UsageLimiter",
    "caller_from_request",
    "labelled_caller",
    "reserved",
]
