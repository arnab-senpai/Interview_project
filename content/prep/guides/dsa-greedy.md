---
id: dsa-greedy
title: "Greedy, on Thali's scooter routes and rider payouts"
track: dsa
kind: primer
format: lesson
patternId: greedy
minutes: 45
summary: "Make the locally best choice and never look back, but only after you have tried to break the rule on a tiny input and can say why it never hurts. Learned on a scooter route with charging hubs, a rider's best earning stretch and a loop of hubs with uneven charge."
sources:
  - { title: "Kleinberg and Tardos, Algorithm Design (2005), chapter 4: greedy algorithms (stays ahead and exchange arguments)" }
  - { title: "Jon Bentley, Programming Pearls (2nd ed.), column 8: the maximum subarray problem (the scanning algorithm)" }
  - { title: "Thali, its riders and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need loops with a running value, `enumerate`, and `sorted`. The intervals lesson from earlier this week used one greedy rule already (keep whatever ends first); this lesson is about when such a rule is safe. About 45 minutes with the exercises.

## The situation: can the scooter reach the last drop?

Thali's Pune riders use electric scooters. A rider's evening route is a line of battery-swap hubs, numbered 0 to n - 1. The swap at hub `i` gives enough charge to ride up to `reach[i]` hubs further (a broken hub gives 0). The rider starts at hub 0. Can they get to the last hub, where the final drop is?

`reach = [2, 3, 1, 1, 4]`: from hub 0, go to hub 1 (charge for 3), then straight to hub 4. Yes.
`reach = [3, 2, 1, 0, 4]`: every path lands on hub 3, whose swap is broken. No.

:::think
Before reading on: the first idea is to try every choice at every hub. How many routes is that for 30 hubs where each lets you go up to 3 further? Then think about it differently: instead of where the rider *goes*, what is the one number that tells you which hubs they *could* reach?
:::

## The obvious fix, and why it hurts

Try every jump from every hub, recursively:

```python
def can_reach_slow(reach: list[int], i: int = 0) -> bool:
    if i >= len(reach) - 1:
        return True
    return any(can_reach_slow(reach, i + step) for step in range(1, reach[i] + 1))

assert can_reach_slow([2, 3, 1, 1, 4])
assert not can_reach_slow([3, 2, 1, 0, 4])
```

Each hub branches up to `reach[i]` ways, so the number of routes grows exponentially, and the failing case is the worst one: it has to try everything before saying no. With memoisation it drops to O(n · max reach), which is still more work than needed.

## The idea: keep the one number that matters

Walk the hubs left to right and track `farthest`, the farthest hub reachable so far. Every hub up to `farthest` is reachable (you can always stop early). If you ever stand on a hub beyond `farthest`, you can't get there, and you can't get anywhere after it either.

This is **greedy**: one pass, a running value, a local decision at each step (stretch `farthest` if this hub does better), and no going back. An analogy: hopping stones across a stream. You don't plan the path; you just keep track of the farthest stone you could step onto.

```python
def can_reach(reach: list[int]) -> bool:
    farthest = 0
    for i, r in enumerate(reach):
        if i > farthest:                 # this hub can't be reached
            return False
        farthest = max(farthest, i + r)
    return True

assert can_reach([2, 3, 1, 1, 4])
assert not can_reach([3, 2, 1, 0, 4])
assert can_reach([0])                    # already at the last hub
```

| hub | reach | farthest before | farthest after |
| --- | --- | --- | --- |
| 0 | 3 | 0 | 3 |
| 1 | 2 | 3 | 3 |
| 2 | 1 | 3 | 3 |
| 3 | 0 | 3 | 3 |
| 4 | 4 | **3**: hub 4 > 3, stuck | |

O(n) time, O(1) memory.

### Fewest swaps

Ops then asks: what is the **fewest** swaps to reach the end? Think of it in rounds. With 0 swaps you cover hub 0. With one swap, every hub up to `0 + reach[0]`. With two, every hub up to the farthest reachable from any hub in round one, and so on. Count rounds until the round covers the last hub.

```python
def fewest_swaps(reach: list[int]) -> int:
    swaps = round_end = farthest = 0
    for i in range(len(reach) - 1):      # never swap at the last hub
        farthest = max(farthest, i + reach[i])
        if i == round_end:               # this round's hubs are used up: swap again
            swaps += 1
            round_end = farthest
    return swaps

assert fewest_swaps([2, 3, 1, 1, 4]) == 2
assert fewest_swaps([0]) == 0
```

That is BFS by levels without a queue (the graphs lesson in week 7 does it with one).

## The trap: a rule that looks right and is wrong

Thali pays rider bonuses in vouchers. Suppose the vouchers come in ₹10, ₹30 and ₹40, and a rider is owed ₹60. "Give the biggest voucher that fits, repeat" sounds natural:

```python
def vouchers_greedy(values: list[int], amount: int) -> int:
    count = 0
    for v in sorted(values, reverse=True):
        count += amount // v
        amount %= v
    return count if amount == 0 else -1

assert vouchers_greedy([10, 30, 40], 60) == 3     # 40 + 10 + 10
# but 30 + 30 is 2 vouchers: the greedy rule loses
assert vouchers_greedy([1, 2, 5, 10, 20], 38) == 5  # 20 + 10 + 5 + 2 + 1: right for rupee-style values
```

The same rule is right for India's coins and notes and wrong for [10, 30, 40]. You can't tell by looking; you have to **test the rule on small inputs** and then **argue** it. The vouchers question belongs to dynamic programming (week 8).

:::think
Before reading on: why is "farthest reach" safe, when "biggest voucher" is not? What is different about the two decisions?
:::

### Two ways to argue a greedy rule

- **Stays ahead:** after every step, greedy is at least as good as any other solution after the same number of steps. `farthest` is, by definition, at least as far as any route could have got by hub i, so if greedy is stuck, everyone is.
- **Exchange:** take an optimal solution that differs from greedy's first choice. Swap greedy's choice in. Show it is still valid and no worse. Repeat until the optimal solution *is* greedy's. Keep-what-ends-first from the intervals lesson is proved this way: swapping a kept slot for one that ends earlier never blocks anything later.

Vouchers fail the exchange: swapping a ₹30 out for the ₹40 leaves ₹20, which costs two more vouchers. One sentence of argument in an interview is worth more than a page of code.

## A change request: a rider's best stretch

The rider app shows "your best run today". Each hour has a net amount: payout minus fuel and late penalties, so some hours are negative. The best run is the consecutive hours with the largest total.

`net = [-20, 60, -40, 120, -10, 50, 30, -150, 40]`: the best run is hours 1 to 6, 60 - 40 + 120 - 10 + 50 + 30 = 210. It keeps the losing hour 2 because the hours around it more than pay for it.

Trying every start and end is O(n²). The greedy observation (Kadane's scan): carry the best total of a run **ending at this hour**. If that total has gone negative, any run that keeps it would do better by starting fresh here.

```python
def best_run(net: list[int]) -> int:
    best = cur = net[0]
    for x in net[1:]:
        cur = max(x, cur + x)            # extend the run, or start again at this hour
        best = max(best, cur)
    return best

assert best_run([-20, 60, -40, 120, -10, 50, 30, -150, 40]) == 210
assert best_run([-30, -10, -20]) == -10   # all hours lose money: the best run is one hour
```

Starting `best` at 0 is the classic bug: it reports 0 for a day with no profitable hour, which is not a run at all.

## A second change request: a loop of hubs

Some riders do a loop of n hubs and come back to where they started. Hub `i` gives `charge[i]` units, and riding from hub `i` to the next costs `cost[i]`. The tank starts empty. From which hub can the rider complete the loop? (Gas Station.)

Two facts make one pass enough:

1. If total charge is less than total cost, no start works.
2. If you start at hub a and run dry before reaching hub b, then no hub between a and b works as a start either: each of them would arrive at b with less than you had (you reached them with a tank of zero or more). So restart at b.

```python
def loop_start(charge: list[int], cost: list[int]) -> int:
    if sum(charge) < sum(cost):
        return -1
    start = tank = 0
    for i in range(len(charge)):
        tank += charge[i] - cost[i]
        if tank < 0:                     # dry before i + 1: nothing from start..i works
            start, tank = i + 1, 0
    return start

assert loop_start([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]) == 3
assert loop_start([2, 3, 4], [3, 4, 3]) == -1
```

Fact 2 is a stays-ahead argument, and saying it is what makes this answer convincing.

:::qa
? How do I know a problem is greedy before I start?
You usually don't. Write the rule, try to break it on two or three tiny inputs (including ties and all-negative cases), and only then code it. If a small case breaks it, think dynamic programming.
? Is greedy the same as "sort, then one pass"?
Often, but not always. Intervals sort by end; Jump Game and Kadane need no sort. What makes it greedy is that each choice is final and made from what you have seen so far.
? Does the interviewer expect a formal proof?
No. One or two sentences ("stays ahead because...", "if an optimal answer did X, swapping in Y is no worse because...") is what earns the credit. Silence earns none.
? Why does Kadane count as greedy and not dynamic programming?
It is both: `cur` is a one-number DP over "best run ending here". The greedy reading, drop a negative prefix, is the easier one to say in an interview.
:::

## When not to use it

- A small example breaks the rule (vouchers with [10, 30, 40], picking the highest-value slot first when slots pay differently): use dynamic programming.
- The choice now changes which choices are allowed later in ways you can't summarise in one running value: think DP or backtracking.
- You need all solutions, not one best: backtracking (week 6).

## Try it

:::exercise Greedy or not?
For each rule, say whether it is safe, and give the argument or a counterexample: (a) to visit the most restaurants in a food walk where each has opening hours and a 1-hour visit, always go to the one that closes first; (b) to fill a 10 kg delivery bag with the most value, always take the item with the highest value first; (c) to hand out the fewest notes for a ₹380 payout in ₹10, ₹20, ₹50, ₹100, ₹200 and ₹500, always take the biggest note that fits.
--- answer
(a) Safe if each visit is a fixed slot: it is keep-what-ends-first, and the exchange argument applies. (b) Not safe: items of 6 kg worth ₹60 and two of 5 kg worth ₹50 each; highest value first takes the 6 kg one (₹60), but the two 5 kg items fit and give ₹100. That is the knapsack problem, dynamic programming. (c) Safe for India's notes: 200 + 100 + 50 + 20 + 10 is five, and for these values no combination beats biggest-first (you can check every small amount by brute force). It is not a general rule: with ₹10, ₹50 and ₹110 notes, ₹150 is 110 + 4 × 10 (five notes) by the rule, but 3 × 50 is three.
:::

:::exercise Fewest scooter trips
Finish `fewest_trips(weights, limit)`: each number in `weights` is an order's weight in kg. A scooter trip carries **at most two** orders whose total weight is at most `limit`. Every single order weighs at most `limit`. Return the fewest trips to deliver everything. Use a sort and a greedy pairing; say to yourself why it is safe.
--- starter python
```python
def fewest_trips(weights: list[int], limit: int) -> int:
    ...   # your code
```
--- examples
```python
def test_pairs_and_singles():
    """[3, 5, 3, 4] with limit 5: no two fit together, so 4 trips"""
    assert fewest_trips([3, 5, 3, 4], 5) == 4

def test_two_pairs():
    """[3, 2, 2, 1] with limit 3: (3) (2, 1) (2)"""
    assert fewest_trips([3, 2, 2, 1], 3) == 3
```
--- tests
```python
def test_single_order():
    """One order, one trip"""
    assert fewest_trips([4], 5) == 1

def test_all_pair_up():
    """Every order fits with another"""
    assert fewest_trips([1, 2, 3, 4], 5) == 2

def test_exact_limit_pairs():
    """A pair exactly at the limit is allowed"""
    assert fewest_trips([2, 3], 5) == 1

def test_heaviest_with_lightest():
    """Pairing light with light wastes the trip the heavy orders need"""
    assert fewest_trips([1, 1, 4, 4], 5) == 2

def test_input_not_changed():
    """The caller's list keeps its order"""
    w = [5, 1, 4, 2]
    fewest_trips(w, 6)
    assert w == [5, 1, 4, 2]

def test_large_evening():
    """40,000 orders: weights 1..20 repeating, limit 21, so every order pairs"""
    w = [(i % 20) + 1 for i in range(40_000)]
    assert fewest_trips(w, 21) == 20_000
```
--- hint
Sort the weights. Look at the heaviest order left: it needs a trip of its own or a partner. Which partner gives it the best chance?
--- hint
Two pointers: `light` at the start, `heavy` at the end of the sorted list. Every round, the heaviest goes on a trip; if the lightest fits beside it, it goes too. Why it is safe: if any partner fits the heaviest, the lightest does, and swapping the lightest in never blocks another pair.
--- answer
```python
def fewest_trips(weights: list[int], limit: int) -> int:
    w = sorted(weights)
    light, heavy = 0, len(w) - 1
    trips = 0
    while light <= heavy:
        if w[light] + w[heavy] <= limit:
            light += 1                   # the lightest rides along
        heavy -= 1                       # the heaviest always goes
        trips += 1
    return trips
```
:::

## Your toolbox

Added in this lesson:

- Greedy = one local choice at a time, never undone; test the rule on tiny inputs before coding it.
- Argue it in one sentence: stays ahead, or exchange.
- Can you reach the end: track the farthest reachable; fewest steps: count rounds of reach.
- Best consecutive total: carry the best run ending here, drop it when it goes negative.
- Circular route: if the total is enough, restart after every point where the tank goes dry.
- Biggest-first is not always safe (vouchers [10, 30, 40]); when a small case breaks the rule, it is DP.

## Interview notes

### What to say out loud

1. "A greedy rule looks right here. Let me try to break it on a tiny input first." Then try two or three small cases out loud.
2. Give the reason in one sentence: "stays ahead" (after every step, greedy is at least as far as any other solution) or "exchange" (swap the optimal solution's first choice for greedy's; it stays valid and no worse).
3. "If I can find a case where the local best loses, it is not greedy; it is probably dynamic programming."
4. "This is one pass with a running value, so O(n) time and O(1) memory; O(n log n) if the rule needs a sort first."

### When to reach for it

- One pass where a running value (farthest reach, running sum, fuel in the tank) tells you everything you need.
- "Fewest", "most", "can you reach" questions where a simple rule seems to work: earliest end, largest jump, drop a negative prefix.
- The tell that it is **not** greedy: you can find a small example where the local best choice loses. Then it is usually dynamic programming (week 8).

### The habit that separates good answers: test the rule, then argue it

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

### Template 1: the farthest you can reach (Jump Game)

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

### Template 2: drop a prefix that can only hurt (Maximum Subarray)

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

### Template 3: restart after the point of failure (Gas Station)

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

### Complexity to say out loud

O(n) for each template here, O(1) extra memory. If the greedy needs a sort first (intervals, Hand of Straights), O(n log n).

### Bugs that cost people the round

- Coding a greedy rule without testing it on a small counterexample first.
- Saying "greedy works" with no reason. Even one sentence of exchange argument earns credit.
- Kadane starting `best` at 0, which is wrong when every number is negative.
- Off-by-one in Jump Game II: loop to `len(nums) - 1`, because you never jump from the last index.

### Order to solve this week

Maximum Subarray, Jump Game, Gas Station. Stretch: Jump Game II, Hand of Straights (sort and take runs from the smallest card), Partition Labels (last occurrence of each letter, cut when the window closes).
