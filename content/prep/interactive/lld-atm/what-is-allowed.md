Somebody walks up to the machine and presses "withdraw", without a card. Of course that isn't allowed. But who makes sure?

With one `if` in each method, it's quickly done, and quickly forgotten. In the first version of this program, nobody had thought of this case: **card in, no PIN yet, withdraw.** And it paid.

## The idea: a guard at each door

Think of an airport. At the first door, a guard only lets you in with a ticket. Behind it, the next one wants to see your bag. Each guard knows **only their own door**, and says no to everything else.

You've seen this in the vending machine. Each state is a class. The machine always has exactly one of them, and passes every button on to it.

| State | Allowed | Then |
| --- | --- | --- |
| `Idle` | insert a card | `CardIn` |
| `CardIn` | PIN, cancel | `Ready`, or back to `Idle` |
| `Ready` | balance, cancel | stays, or back to `Idle` |

`Atm`, `State` and `Idle` are ready. `State` refuses every button with a `NotNow`, and your classes only add what's allowed.

```task
pin
```

```task
ready
```
