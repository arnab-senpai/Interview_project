The trip is over. These are the numbers:

| Person | Number |
| --- | --- |
| Asha | +600 |
| Chen | +100 |
| Ben | −500 |
| Dev | −200 |

Who gives whom how much? The app should suggest **as few payments as it can**, because nobody wants to send ten.

## The idea: one person less each time

Imagine everybody in one room. The one who owes the **most** goes to the one who's owed the **most**, and gives them as much as fits. After that, at least one of the two is done, and leaves the room.

So the room gets emptier with every payment. That's the whole trick.

Here, Ben gives Asha 500 and leaves. Asha still waits for 100. Dev owes 200: he gives Asha 100, and she leaves. The last 100 go to Chen, and both of them leave. Three payments for four people.

```task
payments
```

```task
keep
```

After "Run", watch the replay. The arrows are the payments, and beside each name stands their number.
