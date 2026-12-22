CityPark now has four gates, and each one runs in a **thread** of its own: four pieces of your program working at the same time. They all count into one number, "cars today".

In the evening the number is too small. Not by much, and not every day. All tests are green.

Look at this line: `cars = cars + 1`. It looks like one step, but it's three: **read** the number, **add** one, **write** it back.

## Watch two people at one whiteboard

```replay
whiteboard
```

Nobody did anything wrong. Each of them did all three steps, only not at the same time as you'd expect.

That's a **race**: the result depends on who is faster. It goes well a thousand times.

## The idea: one key

The three steps must not be split. So there's a **lock**, like the only key to a small room: whoever has it is inside, and everyone else waits at the door. In Python, `with self.lock:` takes the key and gives it back at the end, even after an error.

## Now the gates

Real races are rare, so you couldn't see your mistake here. That's why the kit arranges the worst moment **every time**: right after you've read the number, a second car comes at another gate. If the lock is closed, that gate waits.

```task
lock-it
```

```task
own-tally
```
