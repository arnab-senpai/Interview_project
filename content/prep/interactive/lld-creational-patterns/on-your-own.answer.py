class EnemyFactory:
    def __init__(self):
        self._classes = {}

    def register(self, kind, cls):
        self._classes[kind] = cls

    def make(self, kind):
        if kind not in self._classes:
            raise ValueError(f"unknown enemy {kind}")
        return self._classes[kind]()


class LevelBuilder:
    def __init__(self, factory):
        self._factory = factory
        self._name = None
        self._enemies = []

    def name(self, text):
        self._name = text
        return self

    def add(self, kind, count):
        for _ in range(count):
            self._enemies.append(self._factory.make(kind))
        return self

    def build(self):
        if not self._name:
            raise ValueError("a level needs a name")
        if not self._enemies:
            raise ValueError("a level needs enemies")
        return Level(self._name, list(self._enemies))
