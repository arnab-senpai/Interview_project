Every order goes to the right machine now. Tonight's problem is smaller and nastier: on **one** machine, two people do the right thing at the same moment, and together it goes wrong.

## Picture the bakery

Tara and Imran answer the phones in a bakery. Behind them is a board with today's cakes, and there's one chocolate cake left.

```scene
last-cake
```

Neither of them made a mistake. Each one looked first, and each one saw a cake. The trouble is the time **between looking and writing**. What you saw may no longer be true when you act on it.

## Now the real parts

Our checkout does the same. It reads the coupon, does some work, and marks it as used.

```scene
same-coupon
```

If you run this program once, it's correct. If you run it twice, one after the other, it's correct too. It only fails when two runs **overlap**. That's why nobody saw it in the tests. This kind of bug is called a **race condition**.

## How big is the gap?

Between looking and writing, the checkout works out the price, the discount and the delivery fee.

```bars
the-gap
```

A gap of 200 ms sounds like nothing. But a family that sits at one table orders at the same moment. And at dinner time, thousands of checkouts are open at once.

You can make the gap smaller, but never zero. So the database has to help: it must treat everything from the first look to the last write as **one thing**. That's called a **transaction**. In this module you build one.
