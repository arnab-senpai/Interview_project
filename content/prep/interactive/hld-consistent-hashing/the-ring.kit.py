import hashlib

ROUND = 2 ** 32      # the positions go from 0 up to this number


def place_of(text):
    """A position on the ring for a text. It's always the same one."""
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:4], "big")
