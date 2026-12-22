"And on Friday, thousands of people book at the same time."

Asha wants C3 and C4. Ravi wants C4 and C5. Watch what happens to C4.

```scene
seat-hold-race
```

You know this one by now: looking and taking must be one step. So there's a **lock**. But two questions remain, and that's what the interviewer is waiting for.

**How big?** One lock for the whole app would be right, but then the cinema in Pune waits for the one in Delhi. Two shows never share a seat. So: one lock for each **show**.

**How long?** Only for the moment of holding and the moment of confirming. **Never while somebody is paying.** That takes minutes, and everyone else would stand still.

You write `book`, which does all three: hold, pay, confirm. `hold` and `confirm` are the ones from the last step.

```task
lock-both
```

```task
pay-outside
```
