From Andheri to Worli, there's one direct road. It takes 70 minutes. Over Juhu and Bandra, it's three roads: 10 + 15 + 10 = 35 minutes.

BFS would take the direct one, because it counts **roads**. You want to count **minutes**.

## The idea: fire on a fuse

You light several fuses at once. The fire doesn't care how many knots there are on the way. It reaches first what's nearest **in seconds**.

## Watch it burn

```replay
fuses
```

`min(burning)` looks at every fuse each time. For that, there's a better tool, and you know it already: the heap.

## Now Mumbai

```task
fastest
```

```task
which-way
```
