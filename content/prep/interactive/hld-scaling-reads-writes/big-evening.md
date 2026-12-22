A film star posts a photo of a dosa from Thali. A minute later, **40,000** people a second look at the page of this dish, and **20,000** a second tap on the heart.

There's one database. It can do two things well, and one badly:

- **Read:** about 100,000 rows a second. One page needs 5 rows.
- **Write** to many different rows: about 15,000 a second.
- Write to **one and the same** row: only about 1,000 a second, because one after the other has to wait.

## The idea: a kitchen with one cook

If everybody asks the cook what's on today, no one cooks any more. So you do this:

- You put a **board** outside. Everybody reads it, and nobody asks. That's a cache.
- When the board has to be written anew, **one** person goes in and asks, and not all forty at the door.
- The waiter doesn't carry each fork to the kitchen on its own. They **gather** a tray, and go once.

A second cook would help, too. But that's expensive, and most days you don't need one.

## Now decide
