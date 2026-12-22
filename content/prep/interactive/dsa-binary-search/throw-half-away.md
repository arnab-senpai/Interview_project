Thali keeps every order of the last month in a list, sorted by time. That's about 2 million orders. All day long, support asks things like "what was the first order after 7 p.m. on the 14th?"

You could read from the start. But for a time near the end of the month, that means 2 million looks for **one** question.

## The idea: the phone book

You don't read a phone book from page 1. You open it in the middle, see that your name comes later, and forget **half the book** with one look. Then you do the same with the other half.

## Watch it on a different problem

An app worked, and then some version broke it. Every version after that is broken too. Testing one takes an hour, so you want to test as few as possible.

```replay
first-bad
```

Two details make it safe:

- A version that passes the test **stays** (`hi = mid`), because it may be the answer.
- A version that fails **goes** (`lo = mid + 1`), because it can't be.

So the part that's left gets smaller every time, and the loop always ends.

## Now the orders

```task
first-order
```

```task
nobody
```
