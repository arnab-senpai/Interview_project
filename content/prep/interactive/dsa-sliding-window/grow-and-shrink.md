A Thali rider's bag has **two compartments**, and each holds orders from one restaurant. The app lists the next pickups in order. Which is the longest run of pickups, one after another, that the rider can do in one trip?

`Anand, Bawarchi, Anand, Chutneys, Chutneys, Anand, Chutneys, Bawarchi`

The simple way tries every start and every end. For a day of 50,000 pickups that is more than a billion runs to check. Most of that work is wasted, and one idea removes it.

## The idea: a caterpillar

Think of a caterpillar on a branch. Its **head** stretches forward one step. If its body is now too long, its **tail** pulls in until it fits. Then the head stretches again.

It works because of two facts:

- Taking one more pickup in can only **add** a restaurant.
- Letting the first pickup go can only **remove** one.

So when a run breaks the rule, making it longer never helps. Only the tail can fix it.

## Watch it on a different problem

A kitchen can handle at most 8 orders in one stretch. What is its longest calm stretch of minutes? The loop makes three moves, again and again: **take one in, shrink while the rule is broken, record.**

```replay
calm-minutes
```

## Now the rider's bag

The kitchen's window remembers a total. The bag has to remember **which restaurants** are in it and how many pickups each has, so it uses a `Counter`.

```task
take-it-in
```

Run it on the rider's list and look at the picture: the window takes in a third restaurant and just carries on. Now it needs a tail that moves.

```task
pull-the-tail
```
