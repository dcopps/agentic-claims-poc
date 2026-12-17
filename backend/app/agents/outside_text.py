"""
Text from outside the insurer, prepared for an agent's instructions.

Strategy: two small, separate jobs, both done in code immediately before a
user message is assembled.

  - `shown_copy` makes the copy of a text that a model is shown. Characters a
    person reading the claim on a page cannot see are removed from that copy,
    because an agent should not be shown text the claim's reviewer cannot see.
    The original is never altered: the stored claim, the search query and
    every audit record of what an agent produced keep it as written.
  - `marker_for` makes the marker that the user template's two boundary lines
    carry. It is random, made for one model call, and so cannot be typed in
    advance by whoever wrote the text. The lines themselves, and every word
    that explains them to the model, live in the prompt files.

Neither is a guarantee about what a model will do with the text; they are what
code can make certain. What is removed is counted and logged, never the text.
"""

from __future__ import annotations

import json
import logging
import re
import secrets
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from uuid import UUID

_LOGGER = logging.getLogger(__name__)

# The marker is this many random bytes, written as twice as many hexadecimal
# characters: 2**64 possibilities, far beyond guessing, and short enough to
# read on the audit page.
MARKER_BYTES = 8

# How many markers are tried before the call is abandoned. A marker occurring
# in the text by chance has a probability near 2**-64, so even a second try is
# never needed in practice; a run of collisions means the marker's source is
# broken or predictable, which must be seen, not worked around.
MAX_MARKER_ATTEMPTS = 4

_LINE_BREAKS = re.compile(r"\r\n?")
_KEPT_CONTROLS = frozenset("\n\t")

# Format characters (category Cf) that a reader *does* see: the Arabic, Syriac
# and Kaithi signs that draw a mark over the digits that follow. Category Cf
# is otherwise invisible, so these are the exceptions to removing it.
_VISIBLE_FORMAT = frozenset(
    chr(code)
    for code in (
        *range(0x0600, 0x0606),
        0x06DD,
        0x070F,
        0x0890,
        0x0891,
        0x08E2,
        0x110BD,
        0x110CD,
    )
)

# Letters, marks and spaces that are not format characters and still display
# as nothing: the Hangul fillers, the braille blank, the combining grapheme
# joiner. A short named list, because no Unicode category picks them out.
_BLANK = frozenset(chr(code) for code in (0x034F, 0x115F, 0x1160, 0x2800, 0x3164, 0xFFA0))

_VARIATION_SELECTOR_RANGES = ((0xFE00, 0xFE0F), (0xE0100, 0xE01EF), (0x180B, 0x180D))

RemovedClass = str
FORMAT: RemovedClass = "format"
CONTROL: RemovedClass = "control"
VARIATION_SELECTOR: RemovedClass = "variation_selector"
BLANK: RemovedClass = "blank"


@dataclass(frozen=True)
class ShownText:
    """The copy of a text a model is shown, and what was removed to make it."""

    text: str
    removed: Mapping[RemovedClass, int] = field(default_factory=dict)

    @property
    def altered(self) -> bool:
        return bool(self.removed)


class MarkerError(RuntimeError):
    """No usable marker could be made: the marker's source is not behaving as random."""


def shown_copy(text: str) -> ShownText:
    """
    Return the copy of `text` to place in a model's instructions.

    Line endings are made uniform first (not counted: nothing a person sees
    changes). Every character is then kept or dropped by `_removed_class`, and
    the drops are counted by class so the caller can record that they happened
    without recording what they were.
    """
    uniform = _LINE_BREAKS.sub("\n", text)
    removed: Counter[RemovedClass] = Counter()
    kept: list[str] = []
    for char in uniform:
        reason = _removed_class(char)
        if reason is None:
            kept.append(char)
        else:
            removed[reason] += 1
    return ShownText(text="".join(kept), removed=dict(removed))


def new_marker() -> str:
    """A fresh marker from the operating system's random source."""
    return secrets.token_hex(MARKER_BYTES)


def marker_for(texts: Iterable[str], make: Callable[[], str] = new_marker) -> str:
    """
    Return a marker that occurs in none of `texts`.

    The texts are the ones about to be placed between the marker's lines. A
    marker found inside one of them would let that text close its own
    boundary, so it is discarded and another is made. Comparison ignores case
    because a model would not distinguish the two spellings either.
    """
    haystacks = [text.lower() for text in texts]
    tried: list[str] = []
    for _ in range(MAX_MARKER_ATTEMPTS):
        marker = make()
        # A marker that is empty would match everywhere and mark nothing: a
        # broken maker, not a collision, and reported as such.
        if not marker:
            raise MarkerError("marker_for: the marker maker returned an empty marker")
        if not any(marker.lower() in haystack for haystack in haystacks):
            return marker
        tried.append(marker)
    raise MarkerError(
        "marker_for: expected a marker absent from the text to be marked; "
        f"{MAX_MARKER_ATTEMPTS} markers in a row occurred in it "
        f"(lengths {[len(m) for m in tried]}). The marker's source is not random."
    )


def log_removed(
    shown: ShownText, *, agent: str, text_name: str, run_id: UUID | None
) -> None:
    """
    Record that invisible characters were removed from a text shown to a model.

    One JSON line, only when something was removed. It carries counts by class
    and where it happened; never the text and never the characters, so the log
    cannot become a second copy of what a claimant wrote.
    """
    if not shown.altered:
        return
    _LOGGER.info(
        json.dumps(
            {
                "event": "invisible_characters_removed",
                "agent": agent,
                "text": text_name,
                "correlation_id": str(run_id) if run_id is not None else None,
                "removed": dict(sorted(shown.removed.items())),
            }
        )
    )


def _removed_class(char: str) -> RemovedClass | None:
    """Name the class a character is removed under, or `None` to keep it."""
    if char in _BLANK:
        return BLANK
    code = ord(char)
    if any(low <= code <= high for low, high in _VARIATION_SELECTOR_RANGES):
        return VARIATION_SELECTOR
    category = unicodedata.category(char)
    if category == "Cf":
        return None if char in _VISIBLE_FORMAT else FORMAT
    if category == "Cc":
        return None if char in _KEPT_CONTROLS else CONTROL
    return None
