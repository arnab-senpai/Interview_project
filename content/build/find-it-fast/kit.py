"""What your code runs on. You can use everything here; you don't need to change it.

An order is a row: (customer, order number, amount). Python compares rows from left to right,
so sorted(rows) puts them in order of customer, and each customer's orders in order of number.
"""
import heapq
from bisect import bisect_left


class Files:
    """Files on one disk. A file is a row of pages, and a page holds 10 orders.

    The disk always hands over a whole page. Fetching one from somewhere in a file is slow.
    Going through many pages from start to end is quick for each page.
    """

    PAGE = 10         # orders in one page
    READ_MS = 1.0     # fetch one page
    NEXT_MS = 0.05    # each page, when a file is read or written from start to end
    APPEND_MS = 0.25  # one order's share of a sync, as in the last module

    def __init__(self):
        self._files = {}
        self.clock = 0.0  # milliseconds of work done so far

    def pages(self, name):
        """How many pages the file has. 0 when there is no such file."""
        return -(-len(self._files.get(name, ())) // self.PAGE)

    def read(self, name, page):
        """The rows in one page. The first page is 0."""
        if not 0 <= page < self.pages(name):
            raise IndexError(f"{name} has {self.pages(name)} pages, so there is no page {page}")
        self.clock += self.READ_MS
        return self._files[name][page * self.PAGE:(page + 1) * self.PAGE]

    def read_all(self, name):
        """Every row in the file, read from start to end."""
        self.clock += self.NEXT_MS * self.pages(name)
        return list(self._files.get(name, ()))

    def append(self, name, row):
        """Adds one row at the end."""
        self.clock += self.APPEND_MS
        self._files.setdefault(name, []).append(row)

    def write(self, name, rows):
        """Writes a whole new file."""
        self._files[name] = list(rows)
        self.clock += self.NEXT_MS * self.pages(name)

    def insert(self, name, row):
        """Puts one row in its sorted place. The rows after it move up, so every page from there on is written again."""
        rows = self._files.setdefault(name, [])
        at = bisect_left(rows, row)
        rows.insert(at, row)
        self.clock += self.NEXT_MS * (self.pages(name) - at // self.PAGE)

    def delete(self, name):
        self._files.pop(name, None)
