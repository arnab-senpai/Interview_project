In module 4, you put the same orders on three machines, so that one of them may break. That doesn't help tonight. Every machine has **all** the orders, so all of them are full at the same moment.

This time each machine gets **different** orders. Let's start in a cloakroom, where the same thing goes wrong every winter.

## Picture the cloakroom

A theatre has 400 guests and one cloakroom counter.

```scene
one-counter
```

The rule does two jobs. It spreads the coats, and later it tells the guest where to look. Nobody has to walk along all four counters and ask.

## Now the real parts

A counter is a database machine, and a coat is an order. Each machine has a part of the orders, and nobody has all of them. Such a part is called a **shard**.

```scene
four-machines
```

What a customer has is now all in one place. So "My orders" still asks a single machine.

## Not every rule spreads

You can split orders by anything that is written on them. But look at who gets the work at 8 pm:

```bars
split-by-what
```

Splitting by date looks tidy, and it's the classic mistake. Old orders are spread over many machines, and still **every new order goes to the same one**, because they are all from today.

A good rule uses something with many different values, and at any moment many of them are busy. For Thali that's the customer. The thing you split by is called the **partition key**.
