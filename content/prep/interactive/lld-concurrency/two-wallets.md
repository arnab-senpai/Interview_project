Families have wallets at CityPark and send each other money. Each wallet has its **own** lock, so that two families never wait for each other. A transfer needs both locks: the one it takes from, and the one it gives to.

Then one evening the program stands still. No error, no load. It just does nothing any more.

```scene
deadlock-wallets
```

Asha has X and waits for Y. Ravi has Y and waits for X. Each waits for the other, and neither lets go. That's a **deadlock**.

## The idea: everyone starts on the same side

Think of a narrow bridge with a gate at each end, and you need both keys to cross. If one takes the left key first and the other the right one, both stand there forever.

The way out is a rule for **everybody**: first the left key, then the right one, no matter which way you're going. Whoever has the left key will also get the right one.

For wallets, "left" can be the smaller number.

```task
both-locks
```

```task
same-order
```
