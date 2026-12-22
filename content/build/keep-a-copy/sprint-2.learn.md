The app comes back after 3 seconds, but some orders don't. They had been confirmed, and the leader died before it could send them on.

```scene
too-early
```

You have seen this mistake before. In module 1, "it's in" was said before the order was on the disk. Now it is said before the order is on a **second machine**.

## Wait for one follower

So Asha waits with her answer until somebody else has written the booking down too.

Does she need to wait for both? Then every booking would take as long as the slowest helper. And if one of them is ill, nobody could book at all.

```bars
who-to-wait-for
```

Two of three is enough. It survives the loss of any one machine, and it doesn't care if one is slow or away.

```python
helpers = ["Bilal is ill", "Chitra", "Divya"]
have = 1    # Asha herself
for helper in helpers:
    if have >= 2:
        break
    if "ill" not in helper:
        have += 1
have, helper    # gives (2, "Divya")
```

The loop skipped Bilal, counted Chitra, and stopped when it came to Divya.

```task
wait-for-two
```

## Say no when it isn't safe

If both helpers are away, Asha can't promise anything. Then the honest answer is "please try again", and not "it's in".

This is a real decision. For those moments you choose **no order** over **an order that may be lost**. For an order with money in it, that's usually right.

```task
say-no
```

An order that wasn't confirmed can still be in the leader's list, and it may turn up later. That's allowed, because nobody was promised anything. A customer who tries again could then have two, which is why orders carry a key that stops doubles. The HLD lesson on retries covers that.

## Don't take over alone

One hole is left. Suppose Asha goes home ill, and at that moment Bilal is on the phone. Chitra is asked to take over, and she can't reach either of them.

```scene
two-of-three
```

Every confirmed booking is in **two** of the three books. Chitra has looked into one, her own. If she looks into one more, she has seen two of three, and at least one of those must have it. Any two groups of two out of three share somebody.

```python
from itertools import combinations
names = ["Asha", "Bilal", "Chitra"]
pairs = [set(p) for p in combinations(names, 2)]
all(a & b for a in pairs for b in pairs)    # gives True
```

More than half is called a **majority** or a **quorum**, and this overlap is the reason for it.

```task
two-to-lead
```
