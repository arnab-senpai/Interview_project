A different kind of request: "Every floor has a board that shows the free spots. It must update when a car parks or leaves. The app wants the same news. So does the monthly report."

The quick way is for the lot to call each of them: `self.board.show(...)`, `self.app.push(...)`, `self.report.add(...)`. Then the lot has to change for every team, and a bug in the app's code stops cars from parking.

This is not a rule that varies. It is **one event that many parts care about**.

## The idea: a newspaper round

A newspaper keeps a list of addresses and delivers to each one. It doesn't know what you do with the paper. When someone new subscribes, only the list gets longer.

## Watch it on a different problem

A kitchen runs out of dosas. The menu page and the waiters both need to know. Count how many times the cook speaks, and how many objects hear it.

```replay
sold-out
```

## Now the parking lot

`Lot` is started for you. `Board` is there to try it with.

```task
subscribe-and-tell
```

Then the app team has a bad day.

```task
survive-a-crash
```
