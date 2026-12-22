**A locker is free when it holds no parcel.** There is no separate flag and no second list of free lockers, so the two can never disagree. With thousands of lockers you would keep a queue of free ones per size, and then one place must update both.

**Sizes are an ordered list.** "Fits" is a comparison of two positions. A new size is one more entry.

**Take the locker, then send the message.** `send_code` is slow and other couriers keep working. The parcel is put in its locker first and taken out again if the message fails. The other order lets two couriers find the same free door.

**Expired is a question about time.** `is_expired(now)` answers it. Nothing runs in the background, and the locker stays taken until somebody empties it, as in real life.

**The code belongs to the parcel, and it is checked against every parcel inside,** also the expired ones. A six-digit code repeats sooner than people expect.

**The surprise became one small class.** `Keypad` counts and blocks. `pick_up` asks it once and tells it the result. `deliver` never sees it, so couriers are not blocked.

**What this leaves out.** With real threads, finding a locker and taking it must happen under one lock, and sending must happen outside it. A lost message needs a way to send again.
