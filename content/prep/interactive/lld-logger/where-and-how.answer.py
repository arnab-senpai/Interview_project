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
        entry = Entry(self.clock(), level, self.name, message)
        line = self.form.line(entry)
        for place in self.places:
            try:
                place.write(line)
            except OSError:
                self.failed += 1


class Json:
    def line(self, entry):
        return json.dumps({
            "time": entry.time,
            "level": entry.level,
            "name": entry.name,
            "message": entry.message,
        })
