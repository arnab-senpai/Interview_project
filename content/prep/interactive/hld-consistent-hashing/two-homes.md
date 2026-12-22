A cache may forget things. A **database** may not. So stores such as Cassandra keep each entry on several servers, usually three.

Which three? They use the ring for that, too: go clockwise and take the first three. But there's a trap. Each server has **many places** on the ring, so the next point can be the same server again. Three copies on one machine are no safety at all.

## Watch somebody choose two judges

At a cooking contest the judges sit around a table. You need two, and they must be from **different schools**.

```replay
judges
```

## Now the copies

`first_after(points, place)` gives you the index of the first point clockwise. You wrote that part in the first step.

```task
different-servers
```

```task
one-is-down
```
