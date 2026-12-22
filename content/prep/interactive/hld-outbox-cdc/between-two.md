**Saturday, 8:10 p.m.** Asha orders, and the app says "ordered". The order is in the database. But the restaurant has never heard of it, and Asha waits 50 minutes for food that nobody cooked.

What happened? The order service writes to **two** places: first the order into the database, then the event into the broker. Between the two, this server was restarted for a new version. The first line had run, and the second never did.

A week before, another team had it the other way round: first the event, then the database. The database refused the order, but the event was already out. A restaurant cooked for an order that doesn't exist.

"Then try again until it works." Who should try again? The program that would do it is the one that died.

## The idea: one slip for both

In a shop, the cashier sells the last bread and has to call the baker. During the rush there's no time to phone. So they write both on the **same line of the same book**: "sold: last bread. To do: call the baker." In the evening, someone goes through the book and makes the calls.

There can't be a sale without its to-do, because it's one line.

## Your goals

Let the program die at **every** possible moment, on both sides. Still:

- no order that the restaurant doesn't hear about,
- no food for orders that don't exist,
- and nothing is cooked twice.
