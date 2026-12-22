class Loggers:
    def __init__(self, level):
        self.levels = {"": level}   # name -> level; "" is for everybody
        self.loggers = {}           # name -> Logger

    def get(self, name):
        if name not in self.loggers:
            self.loggers[name] = Logger(name, self)
        return self.loggers[name]

    def set_level(self, name, level):
        self.levels[name] = level

    def level_of(self, name):
        while name not in self.levels:
            name = name.rpartition(".")[0]
        return self.levels[name]
