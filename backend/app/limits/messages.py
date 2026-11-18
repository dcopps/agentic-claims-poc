"""
The sentences a caller reads when a model-calling action is refused.

They live once, here, and are used by the API's 429 / 503 and by the MCP
`run_scenario` tool's error, so the two cannot differ. Each is written to be
shown to a visitor as it stands: no code, no number, no internal name.
"""

from __future__ import annotations

DAILY_LIMIT_REACHED = (
    "Today's limit for this demonstration has been reached. Please try again tomorrow."
)
CALLER_LIMIT_REACHED = (
    "You have started several runs in a short time. Please wait a few minutes and try again."
)
LIMIT_UNAVAILABLE = (
    "The system cannot check its usage limit at the moment, so nothing was started. "
    "Please try again in a minute."
)

# The MCP tool's `code: message` prefixes for the two kinds of refusal.
LIMIT_REACHED_CODE = "limit_reached"
LIMIT_UNAVAILABLE_CODE = "limit_unavailable"
