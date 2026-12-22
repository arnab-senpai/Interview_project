import itertools


class SmallestFirst:
    def pick(self, lockers, size):
        fits = [k for k in lockers if k.parcel is None and k.size >= size]
        return min(fits, key=lambda k: k.size, default=None)


class LockerStation:
    def __init__(self, lockers, rule):
        self._lockers = lockers
        self._rule = rule
        self._waiting = {}   # code -> locker
        self._codes = itertools.count(1001)
        self._listeners = []

    def subscribe(self, listener):
        self._listeners.append(listener)

    def drop(self, parcel, size):
        # With several screens: hold a lock from here ...
        locker = self._rule.pick(self._lockers, size)
        if locker is None:
            raise ValueError("no locker is free")
        locker.parcel = parcel
        code = next(self._codes)
        self._waiting[code] = locker
        # ... to here. The listeners come after it.
        for listener in self._listeners:
            try:
                listener.parcel_ready(parcel, code)
            except Exception:
                pass  # in real code, log it
        return code

    def pick_up(self, code):
        locker = self._waiting.pop(code, None)
        if locker is None:
            raise ValueError("unknown or used code")
        parcel, locker.parcel = locker.parcel, None
        return parcel
