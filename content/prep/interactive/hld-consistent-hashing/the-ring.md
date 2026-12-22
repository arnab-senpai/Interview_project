**Diwali, 7:55 in the evening.** Thali keeps its menus in four cache servers, so the database hardly has any work. The rule for where a menu is: `hash % 4`.

To be safe, someone adds a **fifth** server. The rule is now `hash % 5`. A minute later the database gets about **27 times** its usual load, and menus take 6 seconds.

What happened? With `% 5` almost every menu belongs to **another** server than before, and there it's missing. Four full caches, and nobody finds anything in them.

## The idea: a ring road

Put the servers on a **circle**. Each menu gets a place on the circle, too. From there you go clockwise, and the first server you meet has it.

## Watch it with petrol stations

```replay
petrol
```

Now imagine a new station opens at km 60. Who goes there from now on? Only those who come from between 45 and 60. For everyone else nothing changes. **That's the whole trick.**

## Now the servers

`points` is a sorted list of `[position, server]`.

```task
clockwise
```

```task
join
```

Each server gets **many** places on the ring, and not only one. With one place each, four servers cut the circle into very unequal pieces, as if one station had half of the ring road to itself.

Here is the evening again, with a ring:

```scene
ring-add
```
