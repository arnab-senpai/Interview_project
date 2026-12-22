**The second gate opens, and there is trouble at once.** Two drivers stand at the exit, and both have ticket number 1.

Look at the starting code: every gate builds its own counter, and every counter starts at 1.

So there must be only one counter. Many books answer that with a **singleton**: a class that refuses to make a second object. It works, but then the counter is a global variable with a nicer name. Any code can reach it, and in the tests one test's tickets show up in the next.

## The idea: one roll of numbers

A bakery has one roll of numbers for all its counters. The roll doesn't know that it's the only one. The owner simply **bought one** and put it where everyone can reach it.

There's no example this time. You handed parts in before: the channel, the clock, the mailer.

```task
share-it
```

```task
open-the-park
```
