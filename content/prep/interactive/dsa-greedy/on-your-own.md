Thali's hubs in Chennai form a **circle**. A scooter starts at one of them with an empty battery, and drives all the way round, back to where it started.

At hub `i` it gets `charge[i]`, and the way to the next hub costs `cost[i]`. The battery may be empty when it arrives, but never below zero on the way.

Write `start_hub(charge, cost)`: the number of the hub where it can start. If there's none, return -1. If there are several, return the smallest number.

- `start_hub([1, 2, 3, 4, 5], [3, 4, 5, 1, 2])` gives 3
- `start_hub([2, 3, 4], [3, 4, 3])` gives -1
- There can be 100,000 hubs, so trying each one all the way round is too slow.
