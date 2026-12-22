The restaurants have their own copy now, split by **restaurant**, over 16 databases. Every restaurant finds its orders in one place.

Then it's Diwali. A famous chef cooks for one night, and for half an hour **one restaurant gets a fifth of all orders in India**.

All of them have the same key. So all of them go to the same database. Your split is perfectly even, and it doesn't help at all: it spreads **keys**, and not **orders**.

## The idea: more than one counter

If everybody wants the same dish, one counter isn't enough, however many others there are. So you open several counters **for that dish**. You number them, and each guest goes to any one of them:

`chef#0`, `chef#1`, `chef#2` and so on. Each is a key of its own, so each lands in another database.

The price: whoever wants to know how many guests came has to ask at every counter.

- The busiest database should have at most one and a half times the average load.
- Normal restaurants should still find their orders in **one** place.
- The chef's kitchen may ask up to eight.
