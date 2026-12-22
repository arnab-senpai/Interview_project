from dataclasses import dataclass

LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR"]


@dataclass(frozen=True)
class Entry:
    time: str
    level: str
    name: str
    message: str

    @property
    def shown(self):
        return f"{self.level}, {self.message}"


class Plain:
    def line(self, entry):
        return f"{entry.time} {entry.level} {entry.name}: {entry.message}"


class Screen:
    def __init__(self):
        self.lines = []

    def write(self, line):
        self.lines.append(line)


class File:
    def __init__(self):
        self.lines = []

    def write(self, line):
        self.lines.append(line)
