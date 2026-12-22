**The task:** "Design the lifts of an office building. People press buttons on the floors and in the lift."

It sounds like motors and doors. Ask first, and you find out:

- "Do doors, weight and fire alarms matter?" **"No."**
- "Can a lift turn around with people in it?" **"Not while somebody still wants to go further.** They'd be furious."
- "May I count time in ticks, one floor per tick?" **"Fine."**

So two questions are left, and they are the whole problem: **where does a lift go next**, and **which lift goes**?

## The idea: think of a bus

A bus drives along its road and lets people out where they want. It doesn't turn round in the middle because somebody behind it is waving. It drives as far as somebody needs, and **then** it comes back.

A lift is a bus that stands on its end.

## Watch a sweeper

This machine sweeps a corridor. The `x` marks are dirt.

```replay
sweeper
```

It always drives up to the wall. Your lift is cleverer: it turns as soon as nobody is left ahead.

## Now the lift

`ride` gets the `floor` where the lift stands, its direction and the stops. It returns the floors where it opened the door, in order.

```task
on-the-way
```

```task
turn
```
