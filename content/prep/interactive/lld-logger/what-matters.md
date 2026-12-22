**The task:** "Design a logger." That's all the interviewer says, and on purpose.

A logger writes down what a program does: "gate 2 opened", "payment failed". When something breaks at night, those lines are all you have in the morning. So ask first:

- "Are all messages equally important?" **"No.** There's DEBUG, INFO, WARNING and ERROR. In production we want INFO and worse."
- "Where do the lines go?" "To the screen and into a file. **Maybe more places later.**"
- "What does a line look like?" "Time, level, who, message. **Some day we want JSON.**"
- "Do I have to clean up old files?" "No."

Twice you heard "later" and "some day". Write these two down. They're the places where your design has to be able to change.

## The idea: a ship's log

The captain of a ship has a book. Not every wave goes in it, only what matters. And beside each entry stands the time, from the **ship's clock**.

So before writing, the logger asks two things: is this important enough? And what time is it?

## Watch somebody look for a T-shirt

Sizes have an order, and it isn't the alphabet.

```replay
rack
```

## Now the logger

Here, the lines go into the list `self.lines`. The file comes later.

```task
order
```

```task
clock
```
