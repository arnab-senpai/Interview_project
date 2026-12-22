When you order at Thali, several others have to know: the kitchen, the rider, the loyalty points. Each of them has its own program and its own database. So the news has to travel. In this module, it gets lost, doubled and mixed up on the way, and you repair one after the other.

## Picture the front desk

Rosa works at the front desk of a dentist. She writes appointments into her book. Upstairs, Uma prepares the instruments, and she needs to know who is coming.

```scene
phone-rings
```

Rosa has **two things to do** for each appointment: write it down, and tell Uma. Between the two, anything can happen.

## Now the real parts

Our order service does the same two things. It saves the order in its database, and then it sends a message to the kitchen.

```scene
two-writes
```

You know transactions from module 6: all or nothing. But a transaction belongs to **one** database. The order is in one system, and the message goes to another one. No commit covers both.

## Does it help to swap them?

You could send the message first, and save the order afterwards. Then the same crash does something else: the kitchen cooks an order that doesn't exist.

```bars
rare-but-often
```

Such a crash is rare. But at dinner time, "rare" happens every day. And nobody notices it at once, because each system looks fine when you look at it alone.

## Events

What travels is a small note that says what has happened: "order 7 was placed". It's called an **event**. Events go into a **stream**: a list to which you can only add at the end. Nothing is taken out when somebody reads it. So the kitchen, the riders and the loyalty points can all read the same stream, each at their own speed.
