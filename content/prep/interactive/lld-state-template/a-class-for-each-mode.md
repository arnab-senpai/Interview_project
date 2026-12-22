CityPark's exit barrier reacts to events: somebody has paid, a car has driven through. What it does depends on its **mode**. A payment opens a closed barrier. If it's already open, a payment changes nothing.

The first version has an `if mode == ...` in every method. Now a third mode is coming, and all methods have to be changed.

## The idea: one button, many meanings

In a game, the same button makes you jump on land and swim in water. The button hasn't changed. **You're somewhere else.**

```replay
game-button
```

## Now the barrier

`Barrier` passes each event on to its mode. The mode answers with the next one.

```task
three-modes
```

```task
held
```

Here's a longer evening at the barrier, to step through:

```scene
barrier-states
```
