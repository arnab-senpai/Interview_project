In this module, nothing is broken for long. The database is slow for ten seconds, and then it's fine again. But the service doesn't come back. You'll see why, and it's one of the most common reasons for a long outage.

## Picture a school office

It's 7 in the morning, and it has snowed all night. Every family wants to know: is there school today? There's one phone, and Ines answers it.

```scene
redial
```

The question takes Ines ten seconds. On any other morning, that's no problem. But parents who can't get through **call again at once**, and that keeps the line busy for the others. The more it's busy, the more they call.

## Now the real parts

Our order service has ten workers. Each does one request at a time, and needs a quarter of a second. So it can do **40 requests per second**. On a normal evening, 30 arrive.

The app waits two seconds for an answer. Then it gives up on this call, and sends a new one.

```scene
stays-full
```

Look at the last step again. The app has stopped waiting, but **the service doesn't know that**. The old request is still in the line, and a worker will do all the work for it. The answer goes to nobody.

## The service is fast again, and still down

After ten slow seconds, two things have come together:

```bars
calls-a-second
```

- Each customer sends many calls, so far more arrive than the service can do.
- The line is so long that every request is too old when its turn comes. The workers are busy all the time, and **nobody gets an answer**.

And because nobody gets an answer, everybody tries again. The failure feeds itself. The slow database was only the **trigger**. It's gone, and the outage stays.

Engineers call this a **metastable failure**. A service like that doesn't get well on its own. Somebody has to take the load away, or it must have been built in a better way. That's what you do now.
