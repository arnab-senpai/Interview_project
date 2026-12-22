Your class `Traffic` has two halves. The upper half runs in the app and decides when to ask again. The lower half runs in the order service. You begin with the app.

Trying again is a good idea when a single call gets lost. It's a bad idea when the other side has too much to do. The app can't tell the two apart, so it has to be careful.

## Don't all call at the same time

Suppose all parents are told: "wait one minute, and then call again". What happens after a minute?

```scene
all-at-once
```

So there are two rules:

- **Wait longer each time.** 0.2 seconds, 0.4, 0.8 and so on. If it doesn't work the third time, there's probably a bigger problem. This is called **exponential backoff**.
- **Don't wait equally long.** Everybody picks a random time between zero and that limit. The random part is called **jitter**.

```python
[2 ** n for n in (1, 2, 3, 4)]               # gives [2, 4, 8, 16]
[min(10, 2 ** n) for n in (1, 2, 3, 4)]      # gives [2, 4, 8, 10]
0 <= between(0, 8) <= 8                      # gives True
```

`between(low, high)` is in your kit. It gives you a random number.

```task
wait-longer
```

## A budget for trying again

Waiting spreads the calls out, but each customer still sends six of them. In a real outage, that's six times the load. A smaller number helps a bit: with three tries, it's still three times the load.

What you want is this: if **one** call in a hundred fails, try it again. If **all** of them fail, stop.

The parents of one class do it with a jar of coins:

```scene
coin-jar
```

The jar fills up while all is well, and it's empty soon when nothing works. Here's a jar that holds at most 5 coins. Each new call puts in half a coin:

```python
coins, tried_again = 5, 0

for call in range(20):    # all twenty calls fail
    coins = min(5, coins + 0.5)
    if coins >= 1:
        coins -= 1
        tried_again += 1

tried_again    # gives 14
coins          # gives 0.5
```

After a while, only every second call is repeated, because that's what the coins allow. With a tenth of a coin, it would be every tenth. This is called a **retry budget**, and it holds for all customers of the app together.

```task
a-budget
```
