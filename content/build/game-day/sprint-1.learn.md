Your class `Dinner` takes orders. `place` asks five parts, one after the other, and all these calls go through one method: `ask`. That's handy, because what you build there works for every part.

## Until five, and no longer

Next year, Selma still calls everybody. But she decides **before** the call how long she'll wait.

```scene
call-until-five
```

This is a **time limit**, or timeout. Without one, somebody else's problem becomes yours. In code, you say it with the call:

```python
class SlowBand(Parts):
    def behaves(self, part):
        return 45, True, True            # would take 45 minutes

street = SlowBand()
try:
    street.ask("band", None, wait=5)
except Failed as error:
    missing = str(error)

missing       # gives "band"
street.now    # gives 5.0
```

Selma lost 5 minutes, and not 45.

```task
time-limit
```

## Write it down

A time limit protects you, but it also makes the problem quiet. So Selma writes down each call: when, who, and if it worked.

Look at the `raise` at the end of the `except` in this example. It means "I've made my note, and now the error goes on to whoever called me". Without it, the caller would think that everything is fine.

```python
notes = []

def call(helper, minutes):
    try:
        if minutes > 5:
            raise Failed(helper)
    except Failed:
        notes.append((helper, False))
        raise
    notes.append((helper, True))

call("grill", 2)
try:
    call("band", 45)
except Failed:
    pass

notes    # gives [("grill", True), ("band", False)]
```

```task
take-notes
```

## When is it an alarm?

One missed call is no reason to run out of the house. People drop their phones. But if it happens again and again, somebody should look.

```scene
who-is-missing
```

So the alarm asks two questions: were there **enough** failures to be sure, and are they a **large enough share** of all calls?

```python
grill = [True] * 95 + [False] * 5
band = [True] * 10 + [False] * 5
drinks = [True, False]

grill.count(False) > len(grill) / 20      # gives False
band.count(False) > len(band) / 20        # gives True
drinks.count(False) >= 5                  # gives False
```

The alarm **names the part**. "Orders are failing" wakes you up. "The payment is failing" also tells you where to go.

```task
sound-the-alarm
```
