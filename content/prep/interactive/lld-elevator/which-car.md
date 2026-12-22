The building gets a second lift. On floor 4, somebody presses "down". Who goes?

- Lift **A** is on floor 5. It's on its way **up** to 9.
- Lift **B** stands empty on floor 0.

"The nearest one" is quickly said. A is one floor away, and B is four. But A drives to 9 first and then back to 4. That's 4 + 5 = **9 floors**. B only drives **4**.

## The idea: don't ask how near, ask how soon

You're looking for a taxi. One stands beside you at the red light, with a passenger, and has its indicator on for the motorway. Another is parked three streets away. You call the second one.

So don't count the floors between a lift and a person. Count the floors that the lift **still has to drive** until it's there.

## What a lift tells you

Here, a lift is only three facts. `car.name`, `car.floor`, and `car.last`: the last floor in its direction at which it has to stop, or `None` if it's empty. And `car.up` says if it goes up.

```task
real-way
```

```task
only-one
```
