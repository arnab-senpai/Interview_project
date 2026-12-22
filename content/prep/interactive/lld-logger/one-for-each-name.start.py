class Loggers:
    def __init__(self, level):
        self.levels = {"": level}   # name -> level; "" is for everybody
        self.loggers = {}           # name -> Logger

    def get(self, name):
        return Logger(name, self)

    def set_level(self, name, level):
        self.levels[name] = level

    def level_of(self, name):
        return self.levels[""]
