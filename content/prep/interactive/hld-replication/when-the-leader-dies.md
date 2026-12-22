**Friday, 8:20 p.m.** The machine with the leader dies. One of the copies has to take over. That's called **failover**.

Step through it once. The picture uses two other common names: the leader is the **primary**, and a copy is a **replica**.

```scene
failover-lag
```

Three things can go wrong, and you'll find all of them in real incident reports:

- **Lost orders.** The leader said "saved" before a copy had the order.
- **A long stop.** Nobody noticed, or nobody dared to decide.
- **Two leaders.** The old one wasn't dead. It was only cut off for a moment. Now it's back, and it still takes orders. This is called **split brain**.

## One month

The model beside this text plays one month with one real crash of the leader, one copy that is broken for ten minutes, and five short network pauses of 5 seconds each. At dinner there are about 21 orders a second, and the copies are half a second behind.

Set the three switches so that Thali gets through this month.
