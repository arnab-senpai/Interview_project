This is the last module, and it's about all the others at once. You've met a dead machine, a slow part, a double payment and a flood of retries, one at a time. On a real evening, nobody sends them one at a time.

A **game day** is a day on which a team breaks its own system on purpose. Everybody is awake, everybody knows about it, and somebody has a hand on the switch. What you learn on that day, you don't have to learn at 3 am.

## Picture a street party

Selma organises the party in her street. There's a grill, music, a cash desk and a van with drinks. She has a list, and she goes through it from top to bottom.

```scene
party-stops
```

Nothing was wrong with the grill, the cash desk or the drinks. The party stopped because of the **music**, and nobody even needed it to eat. Selma waited politely, without a limit, for something that wasn't important.

## Now the real parts

An order at Thali goes through five parts, one after the other. Each part is a program of its own, and each can break in its own way. A **worker** is what handles one order at a time. We have 20 of them.

```scene
workers-run-out
```

The tips are just suggestions, like "How about a dessert?". But the code treats them like the payment. If they hang, everything hangs.

## More parts, more bad days

Let's say each part works for 99 of 100 orders. That sounds good. But an order needs all five:

```bars
five-parts
```

So with each part you add, your system gets a little worse, **unless** it can live without that part for a while. A system that goes on working when a part of it is broken is called **fault-tolerant**. It isn't one with perfect parts.
