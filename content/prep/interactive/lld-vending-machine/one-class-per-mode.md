**The task:** a vending machine sells one snack. A customer puts in coins, presses the button, and gets the snack and the change. Or they cancel and get their money back.

What a button does depends on what happened before. "Select" without money is an error. "Select" with enough money sells something. Most people start like this:

```python
def select(self):
    if self.mode == "idle":
        raise ValueError("insert money first")
    elif self.mode == "has_money":
        ...
```

Then `insert` needs the same `if`, and so does `cancel`. Three buttons and three modes are nine cases, spread over the whole class.

## The idea: people on a shift

At a reception, the night guard and the day receptionist answer the same question in different ways. Nobody carries a rule book with "if it's night". The **person at the desk** changes, and each one knows their own job.

## Watch it on a different problem

```replay
turnstile
```

## Now the machine

`Machine` is finished. It holds a state and passes every button on. You write the states.

```task
idle
```

```task
has-money
```
