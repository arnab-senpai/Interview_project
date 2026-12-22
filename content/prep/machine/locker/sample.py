from dataclasses import dataclass
from typing import Callable

SIZES = ["S", "M", "L"]  # smallest first
WAIT_SECONDS = 3 * 24 * 60 * 60
MAX_WRONG = 5
BLOCK_SECONDS = 10 * 60


class LockerError(Exception):
    """The station refused, and nothing changed."""


@dataclass
class Parcel:
    id: str
    code: str
    arrived_at: int

    def is_expired(self, now: int) -> bool:
        return now > self.arrived_at + WAIT_SECONDS


@dataclass
class Locker:
    id: str
    size: str
    parcel: Parcel | None = None

    def fits(self, size: str) -> bool:
        return SIZES.index(size) <= SIZES.index(self.size)


class Keypad:
    """Counts wrong codes in a row and blocks for a while after too many."""

    def __init__(self) -> None:
        self._wrong = 0
        self._blocked_until = 0

    def check_open(self, now: int) -> None:
        if now < self._blocked_until:
            raise LockerError("Too many wrong codes. Try again later")

    def wrong(self, now: int) -> None:
        self._wrong += 1
        if self._wrong == MAX_WRONG:
            self._wrong = 0
            self._blocked_until = now + BLOCK_SECONDS

    def right(self) -> None:
        self._wrong = 0


class LockerStation:
    def __init__(self, now: Callable[[], int], send_code: Callable[[str, str], object], new_code: Callable[[], str]) -> None:
        self._now = now
        self._send_code = send_code
        self._new_code = new_code
        self._lockers: list[Locker] = []
        self._keypad = Keypad()

    def add_locker(self, size: str) -> str:
        self._check_size(size)
        locker = Locker(f"locker-{len(self._lockers) + 1}", size)
        self._lockers.append(locker)
        return locker.id

    def deliver(self, parcel_id: str, size: str) -> str:
        self._check_size(size)
        if any(k.parcel.id == parcel_id for k in self._taken()):
            raise LockerError(f"{parcel_id} is already inside")
        locker = self._smallest_free(size)
        locker.parcel = Parcel(parcel_id, self._unused_code(), self._now())  # taken before the slow message
        try:
            self._send_code(parcel_id, locker.parcel.code)
        except Exception as error:
            locker.parcel = None
            raise LockerError("The code could not be sent") from error
        return locker.id

    def pick_up(self, code: str) -> dict:
        now = self._now()
        self._keypad.check_open(now)
        locker = next((k for k in self._taken() if k.parcel.code == code), None)
        if locker is None or locker.parcel.is_expired(now):
            self._keypad.wrong(now)
            raise LockerError("This code does not open a locker")
        self._keypad.right()
        parcel, locker.parcel = locker.parcel, None
        return {"parcel_id": parcel.id, "locker_id": locker.id}

    def collect_expired(self) -> list[str]:
        now = self._now()
        old = sorted((k for k in self._taken() if k.parcel.is_expired(now)), key=lambda k: k.parcel.arrived_at)
        ids = [k.parcel.id for k in old]
        for locker in old:
            locker.parcel = None
        return ids

    def free_lockers(self) -> dict[str, int]:
        return {s: sum(k.size == s and k.parcel is None for k in self._lockers) for s in SIZES}

    def _taken(self) -> list[Locker]:
        return [k for k in self._lockers if k.parcel is not None]

    def _smallest_free(self, size: str) -> Locker:
        free = [k for k in self._lockers if k.parcel is None and k.fits(size)]
        if not free:
            raise LockerError(f"No free locker fits size {size}")
        return min(free, key=lambda k: SIZES.index(k.size))

    def _unused_code(self) -> str:
        used = {k.parcel.code for k in self._taken()}
        while (code := self._new_code()) in used:
            pass
        return code

    def _check_size(self, size: str) -> None:
        if size not in SIZES:
            raise LockerError(f"Unknown size {size}")
