Now to the question for which this problem is given at all. Two things have to happen: the bank takes 500 from the account, and the machine pushes out 500.

- **Bank first:** then the notes jam. The customer has paid and has nothing.
- **Notes first:** then the line to the bank breaks. The customer has 500 that nobody ever takes from the account.

Whichever order you choose, something can break in between. So you need a third step.

## The idea: pencil and ink

```replay
hotel
```

The bank can do that, too. It **sets the money aside**. It's still in the account, but nobody can spend it. After that, there are two ways: take it for good, or let it go again.

## Now the machine

`Bank` and `Drawer` are ready. The tests make them break at the worst moments.

```task
in-order
```

```task
no-line
```
