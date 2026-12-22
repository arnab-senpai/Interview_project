**Operations has a new question.** How quickly can 100 orders come in? They want the fewest minutes in a row whose orders add up to at least a target.

Until now, a small window was always allowed, and you wanted it as **long** as possible. Now a small window isn't enough yet, and you want it as **short** as possible. So the inner loop asks the opposite question:

- **Longest:** "Is it broken? Then shrink until it's fine, and record."
- **Shortest:** "Is it enough? Then record, and shrink to see if less is enough too."

## Watch it on a different problem

A customer scrolls through dishes and wants to see both a dosa and an idli. What is the shortest run that has both? Watch **where** the record happens.

```replay
first-both
```

The first time both are in view, the run is 4 long. It is recorded, the tail lets the first dosa go, and the run is no longer enough. Later a new dosa comes in, and the tail can follow until only three are left.

## Your turn

```task
fewest-minutes
```
