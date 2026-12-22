**The task:** "Design a rate limiter. Our server asks it at every request: may this client in, or not?"

You ask, and find out:

- The limit is for **each client**. 10 requests at once are fine, and after that 5 a second.
- Whoever is over it is refused. Nobody waits.
- Many threads ask at the same time, and the limit must be **exact**.
- The time is passed in, so that tests don't have to sleep.

The first idea is nearly always "count the requests of this minute". See what's wrong with it.

## Watch somebody collect free samples

```replay
free-samples
```

The rule is kept on both days. And still, four samples in two minutes.

## The idea: a coffee machine

A machine makes one cup every few seconds and puts it on a shelf with room for 10. Ten people can take one **at once**. After that, coffee comes only as fast as the machine makes it. Midnight changes nothing.

That's the **token bucket**. If you've done the lesson on gateways, you've already written one. In a real program the machine doesn't run at all: when somebody asks, you work out how much it **would have** made since the last time.

```task
take
```

```task
older-time
```

```task
how-long
```
