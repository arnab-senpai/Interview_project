**The task:** "Design a system in which one part publishes messages, and others can subscribe to them."

An example: at a car park, a gate reports each car. The app wants to know it, the display too, and at night a slow report is made of it.

You ask, and find out:

- "Does everybody get every message, or does each go to only one?" **"Everybody gets everything."**
- "What if somebody is slow?" **"Then only they are late.** The gate must never wait."
- "And if somebody's code breaks?" "Try again. But don't get stuck."
- "Does it have to be stored on disk?" "No, in memory is enough."

In the Observer lesson, the gate called each listener itself. So it waits until the slowest is done. That won't do here.

The next idea is a queue: the gate puts the message in, and somebody takes it out. But then it's **gone**, and the display never hears of it.

## Watch some tenants

```replay
noticeboard
```

## The idea: a book and many bookmarks

All read the same book. Nobody tears out a page after reading it. Each reader has **their own bookmark**. Some are on page 200, others on page 3, and nobody disturbs anybody.

## Now you

`Topic` is the book, and `Reader` is somebody with a bookmark.

```task
publish
```

```task
position
```
