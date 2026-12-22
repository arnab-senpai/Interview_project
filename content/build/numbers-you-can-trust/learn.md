Every morning, Thali's finance team wants one number: how much did customers pay yesterday? It sounds like adding up a list. But the list is never complete, and it isn't in the right order. In this module, you make a number that finance can rely on.

## Picture a bird club

The members of a bird club look out for storks. Whoever sees some writes a postcard: the day, and how many. Greta gets the cards and counts the storks for each day.

```scene
postcards
```

Greta has made no mistake in adding up. She only asked the wrong question: **when did the card come**, and not **when were the storks there**.

## Now the real parts

At Thali, the postcard is a **sale**. When a customer pays at the door, the rider's phone writes down the time and the amount, and sends them to us. Usually that takes a few minutes. In a basement without signal, it takes longer.

```scene
two-times
```

So every sale has two times:

- the **event time**: when it happened. It's `sale.at`, and it's from the phone's clock.
- the **arrival time**: when we got it. It's `sale.arrived`, and it's from our clock.

The program from the ticket takes the arrival time. Most of the day, you wouldn't notice. But around midnight, sales land on the wrong day.

## How much is that?

Only a few sales are really late. Here's how long 12,000 of them were on their way:

```bars
how-late
```

It would be easy if they were all late by the same time. But the last few are late by hours or days, and you never know if there's one more. That's why "yesterday" is harder than it looks: **at no moment can you be sure that everything has arrived.**

## Once a day, or all the time

You could add up all sales once a night. That's called **batch** processing. Or you add each sale at the moment it arrives, and always have a number. That's called **stream** processing. Your report does the second. But both have to answer the same two questions: to which day does a sale belong, and when is a day complete?
