**Monday.** The "My orders" page takes 9 seconds to open. Thali has 365 million orders now, and nobody told the database how to find Asha's. So it reads **all of them**, every time.

A bigger machine would read them faster. But it would still read all of them.

## Watch somebody use a phone book

```replay
phone-book
```

A pile of loose cards would mean reading every card. The book can be opened in the middle, because it's **sorted**. That is all an index is: a sorted copy of a few columns, with a pointer to the full row.

Look at the order inside the book, too. First the surname, then the first name. So the Raos stand together, **and they are already in order**. But try to find everybody called Asha. The book is no help at all.

## Now the orders

This is a real database, small enough for your browser. Before each query it makes a plan, and the checks read that plan: does it jump, or does it read everything?

```task
one-index
```

```task
one-day
```
