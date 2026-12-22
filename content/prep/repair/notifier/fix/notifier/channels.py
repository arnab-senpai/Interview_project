"""One sender per channel. A provider is any function that takes (address, text)."""

from __future__ import annotations

from collections.abc import Callable

Provider = Callable[[str, str], None]
CHANNELS = ("sms", "email", "push")


class ProviderDown(Exception):
    """The provider did not take the message. Trying later may work."""


def build_senders(providers: dict[str, Provider]) -> dict[str, Callable[[str, str], None]]:
    """A sender per channel. SMS texts are cut to 160 characters, because longer ones cost double."""
    return {c: _sender(providers[c], 160 if c == "sms" else None) for c in CHANNELS}


def _sender(provider: Provider, longest: int | None) -> Callable[[str, str], None]:
    """A function of its own, so that each sender keeps its own provider."""
    return lambda address, text: provider(address, text[:longest])
