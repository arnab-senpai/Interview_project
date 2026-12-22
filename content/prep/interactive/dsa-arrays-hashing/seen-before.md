On a slow network, people tap "Pay" twice. Thali then gets the same payment ID twice. Every night, a job has to find such doubles among 200,000 payments.

The simple way compares every payment with every later one. That is about **20 billion** comparisons, more than ten minutes in Python. When Thali doubles in size, it takes four times as long.

## The idea: a bouncer with a list

Think of a bouncer at a party. When a guest arrives, the bouncer doesn't walk through the room and look at every face. They look at a **list of names already inside**.

In Python, that list is a **set**. The question `name in inside` takes about the same time with ten names as with ten million. A normal list has no such trick: `name in some_list` reads the names one by one.

## Watch the bouncer

```replay
guest-list
```

It's always the same two moves: **ask, then write down**.

## Now the payments

```task
ask-then-add
```
