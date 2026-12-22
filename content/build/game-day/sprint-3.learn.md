The tips can't hurt anybody now. What's left are the three parts that you can't leave out: the payment, the database and the kitchen. For these, "go on without it" isn't an answer. But **"not at this moment"** often is.

## Once more, but pay only once

Yara pays at the cash desk with her card. The machine shows an error. Was the money taken or not? She can't know, and Selma can't either.

```scene
numbered-receipt
```

Trying again is right, but only if the second try can't take the money a second time. That's what the number is for. It's called an **idempotency key**, and you know the idea from "Tell everyone else": doing it twice has the same effect as doing it once.

```python
def pay_in(tries):
    box, seen = 0, set()
    for receipt in tries:
        if receipt not in seen:
            seen.add(receipt)
            box += 20
    return box

pay_in(["no. 12", "no. 12", "no. 12"])    # gives 20
pay_in(["no. 12", "no. 13"])              # gives 40
```

And how do you try a few times, and then give up honestly? A loop, and a `raise` in the last round:

```python
def ring(answers):
    for tries in range(1, 4):
        try:
            if not answers[tries - 1]:
                raise Failed("door")
            return f"open after {tries}"
        except Failed:
            if tries == 3:
                raise

ring([False, True, True])     # gives "open after 2"
ring([False, False, True])    # gives "open after 3"
```

```task
pay-once
```

## A slip on the wall

Omar has paid for ice cream, but the van isn't back yet. Selma doesn't give him his money back, and she doesn't let him stand there. She writes a **slip**.

```scene
slip-on-the-wall
```

Up to the payment, an error is fine: nothing has happened yet. **After** the payment, there's no way back. From then on, you owe the customer something, and a problem in your kitchen is your problem and not theirs.

```task
write-a-slip
```

## Go through the slips

A slip only helps if somebody looks at it. Every few minutes, Selma goes along the wall. What works now gets done, and the rest stays.

```python
slips = ["ice for Omar", "chairs for Yara", "ice for Nils"]
here = {"chairs"}

for slip in list(slips):
    if slip.split()[0] in here:
        slips.remove(slip)

slips    # gives ["ice for Omar", "ice for Nils"]
```

There are two small traps here. She goes through a **copy**, `list(slips)`, because taking slips off a list while you go along it skips some. And one slip that doesn't work is no reason to stop, because the next one may be for somebody else.

```task
do-it-later
```

In our program, the slips are in memory. You know from the first module what a power cut does to them. In a real system, they belong into the database or a queue, together with the payment. That's the outbox from "Tell everyone else".
