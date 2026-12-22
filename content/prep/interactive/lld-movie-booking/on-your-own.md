A sports club has several tennis courts. People book a few hours in a row, and don't care which court it is.

Write one class, `Club(courts, hold_for)`. `courts` is a list of names, in the order in which they should be filled. `hold_for` is in seconds.

- `hold(person, first, hours, now)`: finds the **first** court that's free for all of these hours, for example 17, 18 and 19 for `first=17, hours=3`. It returns a pair `(code, court)`. All codes are different. If there's no such court, it's a `ValueError`. The hours must all be on the **same** court
- `confirm(code, now)`: the person has paid, and the hours are theirs for good. If the code is unknown or used, or the hold is over, it's a `ValueError`
- `cancel(code)`: gives the hours back, whether they're paid or not. If the code is unknown or no longer has the hours, it's a `ValueError`

A hold ends `hold_for` seconds after it was made. From that second on, the hours are free for others, without a timer.
