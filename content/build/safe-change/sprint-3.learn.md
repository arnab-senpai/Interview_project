No bad change gets far any more. But 3 of 8 **good** changes were stopped as well. If that happens too often, people stop believing the tool, and switch it off. So it has to be fair.

## A stormy night

One night, the guest behind the new lock complains: "I couldn't sleep". Is it the lock?

```scene
stormy-night
```

Hugo can only tell by comparing. If the others complain just as much, it isn't the lock. In our case, it was the payment partner: for some minutes, payments failed on all 40 servers, with and without the change.

So don't compare with a fixed number. Compare with the servers that **don't have the change yet**, in the same minutes. Your class has `old_servers()` for that.

They will never be exactly equal. We call it bad if the new ones have more than twice the errors, plus one percent:

```python
def looks_bad(new_rate, old_rate):
    return new_rate > 2 * old_rate + 0.01

looks_bad(0.09, 0.08)      # gives False
looks_bad(0.09, 0.005)     # gives True
looks_bad(0.012, 0.005)    # gives False
```

In the first line, both groups are bad: that's the storm. In the third one, the difference is so small that it may be chance.

```task
compare
```

## One guest is no proof

On a quiet night, only three guests come through the new door. One of them drops the card. That's a third of all guests! Should Hugo put the old lock back?

```scene
one-guest
```

With few requests, a single error looks like a big problem, and no error at all doesn't mean much either. There's a third answer besides "good" and "bad": **I don't know yet**.

```python
def verdict(guests, complaints):
    if guests < 20:
        return "unknown"
    return "bad" if complaints / guests > 0.1 else "good"

verdict(3, 1)     # gives "unknown"
verdict(30, 1)    # gives "good"
verdict(30, 9)    # gives "bad"
```

And if you don't know, you wait. You don't put the old version back, and you don't go on either. On a quiet night, a change takes a bit longer. That's all right.

```task
not-yet
```
