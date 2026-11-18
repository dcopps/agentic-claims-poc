"""
The caller of a model-calling action (Prompt 34): where the address is read
from, what a caller can and cannot forge, and what is kept of it (a keyed hash).
"""

from __future__ import annotations

import pytest

from backend.app.limits.caller import (
    UNKNOWN_ADDRESS,
    Caller,
    caller_from_request,
    labelled_caller,
    normalise_address,
)

_SALT = bytes(range(32))
_OTHER_SALT = bytes(range(1, 33))


def _address(forwarded: list[str], peer: str | None, hops: int) -> str | None:
    return caller_from_request(forwarded, peer, hops).address


# --------------------------------------------------------------------------- #
# Which entry is the caller
# --------------------------------------------------------------------------- #


def test_zero_hops_ignores_the_header_and_uses_the_peer() -> None:
    assert _address(["198.51.100.9"], "203.0.113.7", 0) == "203.0.113.7"


def test_one_hop_takes_the_rightmost_entry() -> None:
    assert _address(["198.51.100.9, 203.0.113.7"], "10.0.0.1", 1) == "203.0.113.7"


def test_two_hops_takes_the_second_from_the_right() -> None:
    assert _address(["198.51.100.9, 203.0.113.7, 10.0.0.2"], "10.0.0.1", 2) == "203.0.113.7"


def test_forged_left_hand_entries_are_ignored() -> None:
    honest = _address(["203.0.113.7"], "10.0.0.1", 1)
    forged = _address(["1.1.1.1, 2.2.2.2, 203.0.113.7"], "10.0.0.1", 1)
    assert honest == forged == "203.0.113.7"


def test_several_header_lines_are_one_list() -> None:
    assert _address(["1.1.1.1", "203.0.113.7"], "10.0.0.1", 1) == "203.0.113.7"


def test_a_header_shorter_than_the_setting_falls_back_to_the_peer() -> None:
    assert _address(["203.0.113.7"], "10.0.0.1", 2) == "10.0.0.1"
    assert _address([], "10.0.0.1", 1) == "10.0.0.1"


def test_a_hop_count_one_too_high_trusts_the_forged_entry() -> None:
    # The documented hazard, pinned: with one proxy in front and the setting at
    # two, the entry the caller wrote is the one that is believed. This is why
    # the value is measured on each deployment before it is set.
    assert _address(["9.9.9.9, 203.0.113.7"], "10.0.0.1", 2) == "9.9.9.9"


def test_the_number_of_header_entries_is_kept_for_the_log() -> None:
    assert caller_from_request(["1.1.1.1, 2.2.2.2", "3.3.3.3"], None, 1).forwarded_entries == 3
    assert caller_from_request([], "10.0.0.1", 0).forwarded_entries == 0


def test_negative_hops_are_refused() -> None:
    with pytest.raises(ValueError, match="trusted_hops must be >= 0; found -1"):
        caller_from_request([], "10.0.0.1", -1)


# --------------------------------------------------------------------------- #
# Normalisation
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("203.0.113.7", "203.0.113.7"),
        ("  203.0.113.7 ", "203.0.113.7"),
        ("203.0.113.7:51234", "203.0.113.7"),
        ("[2001:db8:1:2:3:4:5:6]:443", "2001:db8:1:2::"),
        ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::"),
        ("2001:db8:1:2:ffff:ffff:ffff:ffff", "2001:db8:1:2::"),
        ("::ffff:203.0.113.7", "203.0.113.7"),
    ],
)
def test_addresses_are_normalised(raw: str, expected: str) -> None:
    assert normalise_address(raw) == expected


@pytest.mark.parametrize("raw", ["", "testclient", "not an address", "999.1.1.1", "unknown"])
def test_anything_that_is_not_an_address_is_one_shared_key(raw: str) -> None:
    assert normalise_address(raw) == UNKNOWN_ADDRESS


def test_no_peer_and_no_header_is_unknown() -> None:
    assert _address([], None, 0) == UNKNOWN_ADDRESS


def test_two_addresses_in_one_ipv6_block_are_one_caller() -> None:
    a = caller_from_request([], "2001:db8:1:2::1", 0)
    b = caller_from_request([], "2001:db8:1:2:aaaa::9", 0)
    assert a.key(_SALT) == b.key(_SALT)


# --------------------------------------------------------------------------- #
# The key
# --------------------------------------------------------------------------- #


def test_the_key_is_a_hash_and_never_the_address() -> None:
    caller = caller_from_request([], "203.0.113.7", 0)
    key = caller.key(_SALT)
    assert len(key) == 64 and all(c in "0123456789abcdef" for c in key)
    assert "203.0.113.7" not in key


def test_the_same_address_gives_the_same_key_within_a_day_and_another_under_another_salt() -> None:
    first = caller_from_request([], "203.0.113.7", 0)
    second = caller_from_request(["203.0.113.7"], "10.0.0.1", 1)
    assert first.key(_SALT) == second.key(_SALT)
    assert first.key(_SALT) != first.key(_OTHER_SALT)


def test_different_addresses_give_different_keys() -> None:
    a = caller_from_request([], "203.0.113.7", 0)
    b = caller_from_request([], "203.0.113.8", 0)
    assert a.key(_SALT) != b.key(_SALT)


def test_a_short_salt_is_refused() -> None:
    caller = caller_from_request([], "203.0.113.7", 0)
    with pytest.raises(ValueError, match="expected a 32-byte salt; found 4 bytes"):
        caller.key(b"abcd")


def test_the_address_never_appears_in_the_repr() -> None:
    caller = caller_from_request(["203.0.113.7"], "10.0.0.1", 1)
    assert "203.0.113.7" not in repr(caller)
    assert "10.0.0.1" not in repr(caller)


def test_a_label_is_the_key_as_it_stands() -> None:
    caller = labelled_caller("  mcp:shared-token ")
    assert caller.key(_SALT) == "mcp:shared-token"
    assert caller.forwarded_entries is None


def test_a_blank_label_is_refused() -> None:
    with pytest.raises(ValueError, match="expected a non-empty label"):
        labelled_caller("   ")


def test_a_caller_is_an_address_or_a_label_never_both_or_neither() -> None:
    with pytest.raises(ValueError, match="exactly one of address and label"):
        Caller()
    with pytest.raises(ValueError, match="exactly one of address and label"):
        Caller(address="203.0.113.7", label="x")
