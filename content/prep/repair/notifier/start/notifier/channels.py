"""One sender per channel. A provider is any function that takes (address, text)."""

from __future__ import annotations

from collections.abc import Callable

Provider = Callable[[str, str], None]
CHANNELS = ("sms", "email", "push")


class ProviderDown(Exception):
    """The provider did not take the message. Trying later may work."""


def build_senders(providers: dict[str, Provider]) -> dict[str, Callable[[str, str], None]]:
    """A sender per channel. SMS texts are cut to 160 characters, because longer ones cost double."""
    senders = {}
    for channel in CHANNELS:
        provider = providers[channel]
        longest = 160 if channel == "sms" else None
        senders[channel] = lambda address, text: provider(address, text[:longest])
    return senders
