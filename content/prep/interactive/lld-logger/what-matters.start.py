import time


class Logger:
    def __init__(self, name, level, clock):
        self.name = name
        self.level = level      # leave out everything below it
        self.clock = clock      # a function that returns the time
        self.lines = []

    def log(self, level, message):
        if level < self.level:
            return
        now = time.strftime("%H:%M")
        self.lines.append(f"{now} {level} {message}")
