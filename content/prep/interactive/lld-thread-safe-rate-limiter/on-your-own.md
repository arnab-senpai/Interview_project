Somebody tries out thousands of passwords for one account. You build the part that stops them.

Write one class, `LoginGuard(max_wrong, within, locked_for)`. All times are in seconds.

`login(user, correct, now)` is called at each try. `correct` says whether the password was right. It returns:

- `"locked"` if the account is locked at the moment. Then it doesn't matter whether the password was right, and the try isn't counted
- `"in"` if the password was right. All wrong tries of this user are forgotten
- `"wrong"` if it wasn't

If there were `max_wrong` wrong tries within `within` seconds, the account is locked for `locked_for` seconds, starting from the last wrong try. The try that causes it still returns `"wrong"`. A wrong try that is `within` seconds old or older no longer counts. After the lock has ended, everything starts at zero.

Users have nothing to do with each other. Threads aren't part of the task, but think about what you'd say when somebody asks.
