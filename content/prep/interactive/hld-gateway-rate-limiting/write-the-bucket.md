In your head, tokens drip in one by one. The first idea is a timer that adds one token every minute to every bucket. With a million phone numbers, that is a million little jobs for buckets nobody is using.

**The trick: do nothing until someone asks.** Then look at how much time has passed, and add all the missing tokens at once.

## Watch it on a different problem

A tank fills at 20 litres a minute and holds 100. Nobody watches it. When someone asks for the level, it works out what must have flowed in since the last look.

```replay
water-tank
```

At minute 60 it doesn't say 1,140 litres, because the tank is full at 100. A bucket of tokens has the same limit.

## Now the token bucket

`TokenBucket(rate, capacity)` starts full. Times are in seconds, so "one a minute" is a rate of `1 / 60`.

```task
refill
```

```task
allow
```
