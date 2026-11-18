"""
Who is asking: the caller of a model-calling action, without keeping who.

The site has no sign-in, so a caller is the network address a request came
from. An address is personal data, so this module is built to hold it for the
length of one request and no longer: it is read from the request, normalised,
turned into a keyed hash under that day's salt, and never stored, logged or
put in an exception message. `Caller.address` is excluded from `repr` so a
stray `%r` cannot print it.

How the address is found behind a proxy: each proxy appends the address it
received the connection from to `X-Forwarded-For`, so only the right-hand
entries were written by machines the deployment trusts. The caller's address
is the entry `trusted_hops` places from the right; everything to its left was
supplied by the caller and is ignored. With `trusted_hops = 0` the header is
ignored and the connection's own peer address is used.
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
from collections.abc import Sequence
from dataclasses import dataclass, field

# Stands in for an address that cannot be read. Every such request shares one
# count, which is stricter than intended and never looser.
UNKNOWN_ADDRESS = "unknown"

# One subscriber is normally given a whole /64 of IPv6 addresses and can move
# freely within it, so the block, not the single address, is the caller.
_IPV6_CALLER_PREFIX_BITS = 64

_SALT_BYTES = 32


@dataclass(frozen=True)
class Caller:
    """
    One caller, as either a network address or a non-personal label.

    Exactly one of `address` and `label` is set. A label (the MCP token's
    name) is not personal data and is used as the counter key as it stands;
    an address is only ever used through `key`, as a keyed hash.
    """

    address: str | None = field(default=None, repr=False)
    label: str | None = None
    # How many entries the forwarding header carried. Logged so the number of
    # proxies in front of a deployment can be measured without seeing an address.
    forwarded_entries: int | None = None

    def __post_init__(self) -> None:
        # A caller with both or neither is a programming error: the key would
        # be ambiguous or empty, and an empty key would merge every caller.
        if (self.address is None) == (self.label is None):
            raise ValueError("Caller: exactly one of address and label must be set")

    def key(self, salt: bytes) -> str:
        """The counter key: the label as it is, or the address's keyed hash."""
        if self.label is not None:
            return self.label
        if len(salt) != _SALT_BYTES:
            raise ValueError(
                f"Caller.key: expected a {_SALT_BYTES}-byte salt; found {len(salt)} bytes"
            )
        # __post_init__ guarantees an address when there is no label.
        address = self.address or UNKNOWN_ADDRESS
        return hmac.new(salt, address.encode("utf-8"), hashlib.sha256).hexdigest()


def labelled_caller(label: str) -> Caller:
    """A caller known by a non-personal name, e.g. `mcp:shared-token`."""
    cleaned = label.strip()
    if not cleaned:
        raise ValueError("labelled_caller: expected a non-empty label; found a blank one")
    return Caller(label=cleaned)


def caller_from_request(
    forwarded_for: Sequence[str], peer: str | None, trusted_hops: int
) -> Caller:
    """
    Build the caller from a request's forwarding headers and peer address.

    `forwarded_for` is every `X-Forwarded-For` header value in the order
    received (a request may carry several; together they are one list).
    """
    if trusted_hops < 0:
        raise ValueError(f"caller_from_request: trusted_hops must be >= 0; found {trusted_hops}")
    entries = [part.strip() for value in forwarded_for for part in value.split(",")]
    entries = [entry for entry in entries if entry]
    # Fewer entries than trusted hops means the request did not come through
    # the proxies the setting describes; no entry can be trusted, so fall back
    # to the peer, which a caller cannot forge.
    header_is_trusted = 0 < trusted_hops <= len(entries)
    raw = entries[-trusted_hops] if header_is_trusted else (peer or "")
    return Caller(address=normalise_address(raw), forwarded_entries=len(entries))


def normalise_address(raw: str) -> str:
    """
    Reduce an address as received to the form that is hashed.

    Strips a port and IPv6 brackets, folds an IPv4 address written as IPv6
    back to IPv4, and cuts an IPv6 address to its /64. Anything that is not an
    address becomes `UNKNOWN_ADDRESS` rather than an error: the value came
    from a header or a socket, and a caller must not be able to escape the
    limit, or break the request, by sending something unparseable.
    """
    host = _strip_port(raw.strip())
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return UNKNOWN_ADDRESS
    if isinstance(address, ipaddress.IPv6Address):
        if address.ipv4_mapped is not None:
            return str(address.ipv4_mapped)
        block = ipaddress.ip_network((address, _IPV6_CALLER_PREFIX_BITS), strict=False)
        return str(block.network_address)
    return str(address)


def _strip_port(value: str) -> str:
    # "[2001:db8::1]:443" — the bracketed form is the only way an IPv6 address
    # carries a port, so the address is what sits inside the brackets.
    if value.startswith("["):
        return value[1:].split("]", 1)[0]
    # "203.0.113.7:51234" — exactly one colon and a dot is IPv4 with a port;
    # a bare IPv6 address has several colons and is left alone.
    if value.count(":") == 1 and "." in value:
        return value.split(":", 1)[0]
    return value
