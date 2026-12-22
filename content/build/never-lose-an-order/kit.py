"""What your store runs on. You can use everything here; you don't need to change it."""
import json
import zlib


class Disk:
    """One file on a server, with the operating system's cache in front of it.

    write() and append() return as soon as the operating system has the text. That text is in memory:
    if the power fails, any part of it may be missing, and the last piece may be cut in half.
    sync() waits until everything so far is on the physical disk. It is slow (5 ms here;
    real SSDs take from about 0.01 to 3 ms) and it is the only call that makes a promise.
    """

    WRITE_MS = 0.02
    SYNC_MS = 5.0

    def __init__(self, text=""):
        self._on_disk = text
        self._cached = []  # ("write" or "append", text), in order, not yet on the disk
        self.clock = 0.0   # milliseconds of work done so far

    def read(self):
        """The whole file as text, or "" when there is no file yet."""
        text = self._on_disk
        for kind, piece in self._cached:
            text = piece if kind == "write" else text + piece
        return text

    def write(self, text):
        """Replaces the whole file."""
        self._change("write", text)

    def append(self, text):
        """Adds to the end of the file."""
        self._change("append", text)

    def sync(self):
        """Waits until the whole file is on the physical disk."""
        self.clock += self.SYNC_MS
        self._on_disk, self._cached = self.read(), []

    def _change(self, kind, text):
        self.clock += self.WRITE_MS
        self._cached.append((kind, str(text)))


def checksum(text):
    """Eight characters that change when any part of the text changes."""
    return format(zlib.crc32(text.encode()), "08x")
