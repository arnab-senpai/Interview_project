LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR"]


class Logger:
    def __init__(self, name, level, clock):
        self.name = name
        self.level = level      # leave out everything below it
        self.clock = clock      # a function that returns the time
        self.lines = []

    def log(self, level, message):
        if LEVELS.index(level) < LEVELS.index(self.level):
            return
        line = f"{self.clock()} {level} {self.name}: {message}"
        self.lines.append(line)
