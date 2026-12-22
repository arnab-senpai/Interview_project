The menu could be read during the cut. But what about things that people **change** on both sides?

Take the likes of a dish. Before the cut, both cities had 100. During the cut, 7 come in Mumbai and 3 in Kolkata. Then the line is back. Mumbai says 107, and Kolkata says 103. What's right?

- "The larger one": 107. Three likes are lost.
- "The later one": 103 or 107, by chance. Something is lost each time.
- "Add them": 210. The first hundred are counted twice.

It's **110**. But from the two numbers alone, you can't work that out.

## The idea: everybody has their own line

Two waiters keep a tally at the bar. If both write on the same line, there's a mess. So each one gets **their own line**, and only they add marks to it.

When they compare their slips, it's easy. On each line, the slip with **more marks** is the newer one. Take that, and add up at the end.

## Now the likes

Each city has an object `Likes` with its own name. No city ever changes the line of another.

```task
own-line
```

```task
merge
```

```task
unlike
```
