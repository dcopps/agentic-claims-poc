"""
Tests for `outside_text`: the copy of a text a model is shown, and its marker.

Each class of removed character has its own case, so narrowing the table is a
failing test. The marker tests pin the two properties the boundary rests on:
it is new for every call, and it never occurs in the text it encloses.
"""

from __future__ import annotations

import json
import logging
import re
from uuid import uuid4

import pytest

from backend.app.agents.outside_text import (
    MARKER_BYTES,
    MAX_MARKER_ATTEMPTS,
    MarkerError,
    ShownText,
    log_removed,
    marker_for,
    new_marker,
    shown_copy,
)


@pytest.mark.parametrize(
    ("char", "removed_class"),
    [
        ("​", "format"),  # zero-width space
        ("‍", "format"),  # zero-width joiner
        ("‌", "format"),  # zero-width non-joiner
        ("﻿", "format"),  # byte-order mark
        ("­", "format"),  # soft hyphen
        ("⁠", "format"),  # word joiner
        ("‮", "format"),  # right-to-left override
        ("\U000e0041", "format"),  # tag character
        ("️", "variation_selector"),
        ("\U000e0100", "variation_selector"),
        ("\x00", "control"),
        ("\x1b", "control"),
        ("\x7f", "control"),
        ("͏", "blank"),  # combining grapheme joiner
        ("ㅤ", "blank"),  # Hangul filler
        ("⠀", "blank"),  # braille blank
    ],
)
def test_each_class_of_invisible_character_is_removed_and_counted(
    char: str, removed_class: str
) -> None:
    shown = shown_copy(f"burst{char}pipe{char}")
    assert shown.text == "burstpipe"
    assert shown.removed == {removed_class: 2}
    assert shown.altered


def test_text_a_person_can_read_is_returned_unchanged() -> None:
    text = "Burst pipe at Unit 4.\n\tÉtage inondé — £85,000. آب گرفتگی 🙂"
    shown = shown_copy(text)
    assert shown.text == text
    assert shown.removed == {}
    assert not shown.altered


def test_line_breaks_and_tabs_survive_and_line_endings_are_made_uniform() -> None:
    shown = shown_copy("one\r\ntwo\rthree\n\tfour")
    assert shown.text == "one\ntwo\nthree\n\tfour"
    # Making line endings uniform removes nothing a person sees, so it is not counted.
    assert shown.removed == {}


def test_format_characters_a_reader_sees_are_kept() -> None:
    # The Arabic number sign draws a visible mark; it is category Cf and kept.
    shown = shown_copy("؀123")
    assert shown.text == "؀123"
    assert shown.removed == {}


def test_a_joined_emoji_is_shown_as_its_parts() -> None:
    shown = shown_copy("\U0001f468‍\U0001f469")
    assert shown.text == "\U0001f468\U0001f469"
    assert shown.removed == {"format": 1}


def test_a_marker_is_hexadecimal_of_the_stated_length_and_new_each_time() -> None:
    markers = {new_marker() for _ in range(50)}
    assert len(markers) == 50
    assert all(re.fullmatch(rf"[0-9a-f]{{{MARKER_BYTES * 2}}}", m) for m in markers)


def test_marker_for_discards_a_marker_that_occurs_in_the_text() -> None:
    supply = iter(["aaaa1111", "bbbb2222"])
    marker = marker_for(["the text holds AAAA1111 already"], lambda: next(supply))
    # The first marker occurs in the text (case ignored), so the second is used.
    assert marker == "bbbb2222"


def test_marker_for_checks_every_text_it_will_enclose() -> None:
    supply = iter(["aaaa1111", "bbbb2222", "cccc3333"])
    marker = marker_for(["holds aaaa1111", "holds bbbb2222"], lambda: next(supply))
    assert marker == "cccc3333"


def test_marker_for_aborts_when_every_marker_collides() -> None:
    made: list[str] = []

    def always_the_same() -> str:
        made.append("aaaa1111")
        return "aaaa1111"

    with pytest.raises(MarkerError) as excinfo:
        marker_for(["holds aaaa1111"], always_the_same)
    message = str(excinfo.value)
    assert "expected a marker absent from the text to be marked" in message
    assert f"{MAX_MARKER_ATTEMPTS} markers in a row occurred in it" in message
    assert "not random" in message
    # The marker itself is not echoed: the message gives lengths only.
    assert "aaaa1111" not in message
    assert len(made) == MAX_MARKER_ATTEMPTS


def test_marker_for_rejects_an_empty_marker() -> None:
    with pytest.raises(MarkerError, match="returned an empty marker"):
        marker_for(["any text"], lambda: "")


def test_removal_is_logged_with_counts_and_never_the_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    run_id = uuid4()
    shown = shown_copy("SECRETWORD​​️")
    with caplog.at_level(logging.INFO, logger="backend.app.agents.outside_text"):
        log_removed(shown, agent="validator", text_name="narrative", run_id=run_id)
    assert len(caplog.records) == 1
    line = json.loads(caplog.records[0].getMessage())
    assert line == {
        "event": "invisible_characters_removed",
        "agent": "validator",
        "text": "narrative",
        "correlation_id": str(run_id),
        "removed": {"format": 2, "variation_selector": 1},
    }
    assert "SECRETWORD" not in caplog.text
    assert "​" not in caplog.text


def test_nothing_is_logged_when_nothing_was_removed(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger="backend.app.agents.outside_text"):
        log_removed(ShownText(text="plain"), agent="adjuster", text_name="summary", run_id=None)
    assert caplog.records == []
