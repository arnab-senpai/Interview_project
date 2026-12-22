Vehicles need spots of different sizes. The lot finds out with an `if` chain:

```python
if kind == "bike":
    need = 1
elif kind == "car":
    need = 2
```

Billing has a chain like that too, and so does the display board. Each new kind of vehicle has to be added in **three** places.

## The idea: ask the one who knows

A waiter who wants to know how spicy a dish is doesn't keep a list of all dishes. They ask the cook who made it. In the same way, the lot shouldn't **check** what a vehicle is. It should **ask** the vehicle how much room it needs.

## Watch it on a different problem

```replay
how-long
```

## Now the vehicles

`Vehicle` is there already. It's a promise: every vehicle has a plate and can answer `size()`. How it answers is up to each kind.

```task
vehicles-know
```

```task
lot-asks
```
