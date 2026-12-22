import json


class Logger:
    def __init__(self, name, level, clock, form, places):
        self.name = name
        self.level = level
        self.clock = clock
        self.form = form        # has line(entry)
        self.places = places    # each one has write(line)
        self.failed = 0         # how often a place didn't work

    def log(self, level, message):
        if LEVELS.index(level) < LEVELS.index(self.level):
            return


class Json:
    def line(self, entry):
        pass
