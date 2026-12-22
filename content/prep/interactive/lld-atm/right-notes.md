**The task:** "Design the software of a cash machine. Card, PIN, balance, withdraw."

You ask, and find out:

- "How many tries for the PIN?" **"Three.** Then the machine keeps the card."
- "What if it doesn't have the right notes?" **"Then it has to say so before anything happens."**
- "And if the notes jam?" "**That's what I want to hear from you.** Nobody may lose money, neither the customer nor the bank."
- "Paying money in? Refilling?" "No."

There are three questions in it: the notes, the states and the money. The notes come first.

## The idea: lay it out in your head

You're paying at a kiosk, and it costs 90. You don't throw one note after the other on the counter and then find that it won't work out. You look into your purse, work it out in your head, and **then** you take the notes out.

The machine should do that, too. `plan` only thinks. Paying out comes later, in another place.

The notes are a dictionary: `{500: 2, 200: 5, 100: 1}` means two notes of 500, five of 200 and one of 100.

```task
plan-first
```

```task
one-less
```
