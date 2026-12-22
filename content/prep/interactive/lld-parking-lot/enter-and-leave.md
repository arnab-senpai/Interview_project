**The task:** "Design a parking lot." That's all you get. So ask first. After a few questions, you know this:

- There are several floors. Spots and cars have sizes: 1, 2 or 4.
- A car gets a ticket at the entry and shows it at the exit.
- "**For now**, take the lowest floor first, and there the smallest spot that fits."
- "Prices **will change**."
- "There are **two entry gates**."

Write these down. The last three are the reason why this question is asked so often: two things that change, and one that goes wrong only when two people come at once. You'll meet them one after the other.

## First, something that works

Don't start with patterns. Start with a car that gets in and out.

`Spot` and `Ticket` are ready. A spot has a `name`, a `floor`, a `size` and a `plate`. A ticket has a `number`, a `plate` and a `spot`.

```task
nearest-first
```

```task
tickets
```
