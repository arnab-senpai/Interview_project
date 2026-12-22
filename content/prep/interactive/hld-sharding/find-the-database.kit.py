import hashlib


def number_of(text):
    """A big number for a text. It's the same on every server and on every day."""
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:6], "big")
