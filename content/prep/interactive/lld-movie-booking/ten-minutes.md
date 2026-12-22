"And if they close the app and never pay?" Then their jacket lies on the seat forever, and the cinema stays half empty.

So a hold needs an end: **10 minutes**. After that, the seats are free for others.

The first idea is a timer for each hold. On a Friday evening that's ten thousand timers.

## The idea: look at the date

Nobody walks through your fridge to take out the milk that has just gone off. You see it **when you take it out**: the date is on it.

It's the same here. Each hold has `until`, the second at which it ends. Nobody has to do anything at that moment. Whoever wants the seat next looks at it, and sees that it no longer counts.

The current time is passed in as `now`, in seconds. So the tests can jump ahead by ten minutes.

```task
expired
```

```task
too-late
```
