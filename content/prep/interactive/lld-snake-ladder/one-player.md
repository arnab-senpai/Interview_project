**The task:** "Design snakes and ladders." Everybody knows the rules, and that's the trap. It isn't about the game. It's about whether somebody can **test** your code and **change** it.

Ask all the same, because every family plays differently:

- "How large is the board?" "100 squares, but keep it adjustable."
- "Do you have to hit the last square exactly?" **"Yes."**
- "A six: roll again?" "Not for now. **Maybe later.**"
- "How many players?" "Two or more."
- "Is there a screen?" "Later. For now, I want to see that it's right."

## The idea: the board is a list of signs

On each square there's a sign that says where you have to go. On most squares it says "stay here". At the foot of the ladder it says "to 7". At the head of the snake it says "to 3".

So you never need to ask **what** is on a square. You just read the sign.

Before the first roll, the player stands on square 0, beside the board. And the rolls come in as a list, so that you can see exactly what happens.

```task
jumps
```

```task
finish
```
