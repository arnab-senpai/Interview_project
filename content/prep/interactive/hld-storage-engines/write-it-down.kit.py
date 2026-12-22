class File:
    """A file on the disk. It's written once and never changed."""
    opened = 0

    def __init__(self, rows):
        self.rows = dict(rows)

    def find(self, key):
        File.opened += 1
        return self.rows.get(key)
