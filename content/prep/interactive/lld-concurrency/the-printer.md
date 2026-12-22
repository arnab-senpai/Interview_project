Every gate prints a receipt, and there's **one** printer, in the office. It's slow. If the gate waits for it, the barrier stays closed, and the cars stand out on the road.

So the gates should put their receipts somewhere, and the printer takes them from there. But then the paper jams. Nobody takes anything out any more, and the pile grows until the computer has no memory left.

## Watch a restaurant kitchen

```replay
order-rail
```

The rail has only so many clips, and that's **good**. When it's full, the waiter knows at once that something is wrong, and can tell the guests.

## Now the receipts

You build the rail for receipts. It's called a **bounded queue**: a queue with a limit. In Python there's a finished one, `queue.Queue(maxsize=3)`. If you've built it once, you know what it does, and interviewers like to ask for exactly that.

```task
queue
```

```task
no-room
```
