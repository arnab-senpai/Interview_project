**The same Friday, 7:40 p.m.** A customer on a train taps "Pay ₹420". The train goes into a tunnel, and after a while the app says "Something went wrong". They tap again, and it works. The next morning, ₹420 have been taken **twice**.

Did the first payment fail? No. PayCo took the money, and only the **answer** got lost in the tunnel.

A call over a network has three results, not two:

- it worked,
- it failed,
- **you don't know.**

After a timeout you're in the third case. So trying again must be **safe**.

## Watch what "safe to repeat" means

```replay
light-switch
```

"Take ₹420" is like `press`. We want to turn it into something like `switch_on`.

## Step through it once with a key

```scene
pay-retry
```

## Now write it

`Bank` is ready. `charge(amount)` takes the money and returns a receipt.

```task
same-key
```

```task
claim-first
```

```task
other-amount
```
