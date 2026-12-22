The dashboard shows how long deliveries take. The average is no good: one order that takes five hours spoils it. So the team wants the **median**, the one in the middle, and it has to be right after every delivery.

If you kept a sorted list, each new time would push thousands of others along.

## The idea: a class photo in two rows

The shorter half of the class stands on the left, and the taller half on the right. Who's in the middle? You only have to look at two children: the **tallest on the left** and the **shortest on the right**.

Everybody else can stand as they like.

```
low  (the smaller half)          high (the larger half)
  20  30          ← tallest | shortest →          40  50  60
```

One child comes in. They go to the left, the tallest of the left goes over to the right, and if there are now too many on the right, one comes back. Three small moves, and both sides are right again.

There's no example this time. You've seen the minus trick, and the rest is these three moves. Look at your own run in the picture.

```task
two-halves
```
