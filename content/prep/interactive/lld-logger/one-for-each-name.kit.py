LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR"]


class Logger:
    def __init__(self, name, loggers):
        self.name = name
        self.loggers = loggers
        self.lines = []

    def log(self, level, message):
        lowest = self.loggers.level_of(self.name)
        if LEVELS.index(level) >= LEVELS.index(lowest):
            self.lines.append(f"{level} {message}")

    @property
    def shown(self):
        return self.name
