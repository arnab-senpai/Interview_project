Your code now runs on three machines, one `Orders` object on each. `self.me` is the machine it runs on, and `self.others` are the two others. At first, machine A is the leader.

## Send only what is missing

Asha doesn't copy her whole book for Bilal every time. She asks how many bookings he has, and reads out the rest.

```scene
read-out-the-rest
```

In Python, the rest of a list is a slice. This leader has 4 bookings, and the follower has 2:

```python
asha = ["Rao", "Das", "Sen", "Roy"]
bilal = ["Rao", "Das"]
asha[len(bilal):]    # gives ["Sen", "Roy"]
```

A machine's list is `read()`, and its length is `length()`. Both work on `self.me` and on another machine.

```task
send-the-rest
```

## Keep going when one doesn't answer

On a network, another machine can always be out of reach. Asking it raises `Failed`. One broken follower must not stop the other one from getting its copy.

```python
def call(name):
    if name == "Bilal":
        raise Failed("Bilal doesn't answer")
    return "copied"

done = []
for name in ["Bilal", "Chitra"]:
    try:
        done.append(call(name))
    except Failed:
        pass    # try again next time
done    # gives ["copied"]
```

A follower that was away needs no special care. The next time it answers, `send` gives it everything it missed.

```task
copy-to-all
```

## Take over

Someone has to notice that the leader is gone. In our system, the other machines wait **3 seconds** for a sign of life. Then one of them is asked to take over, and `lead` runs there.

But which follower is asked? Bilal and Chitra may not have the same number of bookings, and the one who takes over shouldn't start with the shorter list. So whoever takes over looks at the other's list first.

```task
take-over
```
