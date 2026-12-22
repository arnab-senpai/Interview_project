## What to build

The software of one parcel locker station. It keeps everything in memory. No database, no web server.

- The station has lockers of three sizes: `"S"`, `"M"` and `"L"`.
- A courier delivers a parcel. It goes into the **smallest free locker that fits**. A small parcel may use a large locker when nothing smaller is free.
- The customer gets a code. The code opens the locker **once**. Then the locker is free again.
- A parcel waits **3 days**. After exactly 3 days the code still works. One second later it does not, and the parcel stays inside until a courier takes the old parcels away.

## What the tests call

Start from an empty file. The tests use one class, `LockerStation`. Everything behind it is your design.

```python
class LockerError(Exception): ...   # raise this for anything the station refuses

class LockerStation:
    def __init__(self, now, send_code, new_code): ...
    def add_locker(self, size: str) -> str: ...
    def deliver(self, parcel_id: str, size: str) -> str: ...
    def pick_up(self, code: str) -> dict: ...
    def collect_expired(self) -> list[str]: ...
    def free_lockers(self) -> dict[str, int]: ...
```

| Call | What it does |
|---|---|
| `now()` | Given to you. Returns the time in whole seconds. |
| `send_code(parcel_id, code)` | Given to you. Sends the message. It can take seconds, and other couriers keep using the station while it runs. It raises an exception when the message cannot be sent. |
| `new_code()` | Given to you. Returns six random digits as text. It may return a code that is already in use. |
| `add_locker` | Returns the new locker's id. |
| `deliver` | Returns the id of the locker that was used. Refused when no locker fits, or when this parcel is already inside. |
| `pick_up` | Opens the locker: `{"parcel_id", "locker_id"}`. Refused for a wrong, used or expired code. |
| `collect_expired` | Takes out every expired parcel, frees its locker, and returns the parcel ids, longest waiting first. |
| `free_lockers` | How many are free per size: `{"S": 2, "M": 0, "L": 1}`. |

When the station refuses something, it raises `LockerError` and **changes nothing**. If the message cannot be sent, the delivery is refused too: nobody could open that door.

## How this is judged

Working features come first. Then a reviewer reads your code and asks for a change. So give each rule one home: which locker fits, which code is valid, what counts as expired.

A plan that works for many people: 10 minutes to list the classes, 30 minutes to deliver and pick up with one size, 20 minutes for sizes and expiry, the rest for edge cases.
