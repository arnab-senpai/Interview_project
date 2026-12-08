---
id: dsa-greedy
title: "Greedy"
track: dsa
kind: primer
patternId: greedy
minutes: 30
summary: "Make the locally best choice and never look back, but only after you can say why that choice never hurts. The argument matters as much as the code."
sources:
  - { title: "Kleinberg and Tardos, Algorithm Design (2005), chapter 4: greedy algorithms (stays ahead and exchange arguments)" }
  - { title: "Jon Bentley, Programming Pearls (2nd ed.), column 8: the maximum subarray problem (the scanning algorithm)" }
lastVerified: 2026-12-08
---

## When to reach for it

- One pass where a running value (farthest reach, running sum, fuel in the tank) tells you everything you need.
- "Fewest", "most", "can you reach" questions where a simple rule seems to work: earliest end, largest jump, drop a negative prefix.
- The tell that it is **not** greedy: you can find a small example where the local best choice loses. Then it is usually dynamic programming (week 8).

## The habit that separates good answers: test the rule, then argue it

Before you code a greedy rule, try to break it on a tiny input. Then give one of two arguments:

- **Stays ahead:** after each step, the greedy solution is at least as good as any other solution after the same number of steps. (Earliest-ending interval: after choosing k intervals, greedy's k-th ends no later than anyone else's k-th.)
- **Exchange:** take any optimal solution that differs from greedy at the first step; swap in greedy's choice; it is still valid and no worse. Repeat, and the optimal solution becomes greedy's.

Coin change is the standard warning. With coins [1, 3, 4] and amount 6, "take the largest coin" gives 4 + 1 + 1 (three coins), but 3 + 3 is two. Greedy works for coin systems like India's or the US's, not for every system. That question belongs to dynamic programming.

```python
def greedy_coins(coins: list[int], amount: int) -> int:
    count = 0
    for c in sorted(coins, reverse=True):
        count += amount // c
        amount %= c
    return count if amount == 0 else -1

assert greedy_coins([1, 3, 4], 6) == 3          # but the true answer is 2 (3 + 3)
assert greedy_coins([1, 2, 5, 10], 18) == 4     # 10 + 5 + 2 + 1: right for this system
```

## Template 1: the farthest you can reach (Jump Game)

Each value is the longest jump from that index. Walk left to right, tracking the farthest index reachable so far. If you ever stand on an index beyond it, you are stuck.

```python
def can_jump(nums: list[int]) -> bool:
    reach = 0
    for i, jump in enumerate(nums):
        if i > reach:
            return False
        reach = max(reach, i + jump)
    return True

def min_jumps(nums: list[int]) -> int:
    """Jump Game II: fewest jumps to the end, treating each jump as a BFS level."""
    jumps = level_end = reach = 0
    for i in range(len(nums) - 1):
        reach = max(reach, i + nums[i])
        if i == level_end:                        # used up this jump's range: jump again
            jumps += 1
            level_end = reach
    return jumps

assert can_jump([2, 3, 1, 1, 4]) and not can_jump([3, 2, 1, 0, 4])
assert min_jumps([2, 3, 1, 1, 4]) == 2 and min_jumps([0]) == 0
```

Why it is right: `reach` is exactly the set of indexes reachable so far (all of 0..reach), so if `i > reach`, index i is unreachable, and so is everything after it.

## Template 2: drop a prefix that can only hurt (Maximum Subarray)

Kadane's scan: carry the best sum of a subarray ending here. If that running sum goes negative, any subarray that continues it would be better off starting fresh.

```python
def max_subarray(nums: list[int]) -> int:
    best = cur = nums[0]
    for x in nums[1:]:
        cur = max(x, cur + x)                     # extend, or start again at x
        best = max(best, cur)
    return best

assert max_subarray([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
assert max_subarray([-3, -1, -2]) == -1           # all negative: the answer is one element
```

| x | cur (best ending here) | best |
| --- | --- | --- |
| -2 | -2 | -2 |
| 1 | 1 | 1 |
| -3 | -2 | 1 |
| 4 | 4 | 4 |
| -1 | 3 | 4 |
| 2 | 5 | 5 |
| 1 | 6 | 6 |
| -5 | 1 | 6 |
| 4 | 5 | 6 |

## Template 3: restart after the point of failure (Gas Station)

Two facts make one pass enough. If total gas is less than total cost, no start works. Otherwise, if you run dry going from station a to b, no station between a and b can be the start either (each of them reached b with less fuel than you had), so restart at b + 1.

```python
def can_complete_circuit(gas: list[int], cost: list[int]) -> int:
    if sum(gas) < sum(cost):
        return -1
    start = tank = 0
    for i in range(len(gas)):
        tank += gas[i] - cost[i]
        if tank < 0:
            start, tank = i + 1, 0
    return start

assert can_complete_circuit([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]) == 3
assert can_complete_circuit([2, 3, 4], [3, 4, 3]) == -1
```

## Complexity to say out loud

O(n) for each template here, O(1) extra memory. If the greedy needs a sort first (intervals, Hand of Straights), O(n log n).

## Bugs that cost people the round

- Coding a greedy rule without testing it on a small counterexample first.
- Saying "greedy works" with no reason. Even one sentence of exchange argument earns credit.
- Kadane starting `best` at 0, which is wrong when every number is negative.
- Off-by-one in Jump Game II: loop to `len(nums) - 1`, because you never jump from the last index.

## Order to solve this week

Maximum Subarray, Jump Game, Gas Station. Stretch: Jump Game II, Hand of Straights (sort and take runs from the smallest card), Partition Labels (last occurrence of each letter, cut when the window closes).
