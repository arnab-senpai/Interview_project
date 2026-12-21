---
id: dsa-dp-1d
title: "Dynamic programming, 1-D, on Thali's rider bonuses"
track: dsa
kind: primer
format: lesson
patternId: dp-1d
minutes: 55
summary: "When the answer at position i depends on a few earlier answers: say what dp[i] means in one sentence, write the recurrence, then fill a table (or two variables) from the base cases up. Learned on a rider's bonus slots, paying out vouchers and splitting a search query into dishes."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., chapter 14: Dynamic programming" }
  - { title: "Python docs, functools.cache", url: "https://docs.python.org/3/library/functools.html#functools.cache" }
  - { title: "LeetCode 198, House Robber", url: "https://leetcode.com/problems/house-robber/" }
  - { title: "LeetCode 322, Coin Change", url: "https://leetcode.com/problems/coin-change/" }
  - { title: "Thali, its riders and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need recursion (week 3), backtracking (week 6) and the greedy lesson's voucher counterexample (week 5). About 55 minutes with the exercises.

## The situation: a rider's best evening

Thali pays a bonus for each evening slot a rider covers, and the bonus changes with demand. To stop riders burning out, a rule says: **no two slots in a row**. Given the bonuses, which slots should a rider take for the biggest total?

Bonuses (₹) for six slots from 6 pm: `[40, 90, 60, 30, 80, 20]`. Taking 90 + 30 + 20 = 140 obeys the rule; 90 + 80 = 170 is better; 40 + 60 + 80 = 180 is best.

:::think
Before reading on: greedy "take the biggest bonus that is allowed" picks 90 first. What does it end with? Backtracking would try every allowed set: how many sets is that for 40 slots? Now look at the question "what is the best I can do from slot 3 onwards?" How many times would backtracking ask it?
:::

## The obvious fix, and why it hurts

Greedy, biggest first: 90 (slot 1), then 80 (slot 4), then nothing else fits beside them, so 170. It misses 180.

So try everything. At each slot, either take it (and jump past the next) or skip it:

```python
calls = [0]

def best_from_slow(bonus: list[int], i: int = 0) -> int:
    calls[0] += 1
    if i >= len(bonus):
        return 0
    take = bonus[i] + best_from_slow(bonus, i + 2)
    skip = best_from_slow(bonus, i + 1)
    return max(take, skip)

assert best_from_slow([40, 90, 60, 30, 80, 20]) == 180
calls[0] = 0
best_from_slow([10] * 20)
assert calls[0] == 35_421                   # 20 slots, about 35,000 calls
```

The calls grow like the Fibonacci numbers: every extra slot multiplies them by about 1.6. Forty slots is about 500 million calls. But there are only 21 different questions here, "best from slot i" for i = 0 to 20; the function asks each of them thousands of times.

## The idea: answer each question once

**Dynamic programming** is exactly that: when a problem breaks into smaller problems that **overlap**, solve each one once and remember the answer.

An analogy: a delivery address with a long, confusing set of directions. The first rider to find it writes it down; the next riders read the note instead of getting lost again.

The quickest way, from the slow version: add a cache. Python's `functools.cache` remembers each call's result.

```python
from functools import cache

def best_bonus_memo(bonus: list[int]) -> int:
    @cache
    def best_from(i: int) -> int:           # most bonus from slot i to the end
        if i >= len(bonus):
            return 0
        return max(bonus[i] + best_from(i + 2), best_from(i + 1))
    return best_from(0)

assert best_bonus_memo([40, 90, 60, 30, 80, 20]) == 180
assert best_bonus_memo([10] * 40) == 200
```

That is **top-down** DP: the recursion stays, and each state is computed once. 40 slots now cost about 40 calls. On 5,000 slots, though, the recursion is 5,000 deep and Python stops at 1,000.

### The four steps, and the loop version

Every 1-D DP answer can be said in four steps. Say them before you write code:

1. **State**, one sentence: "best[i] is the most bonus from the first i slots."
2. **Recurrence**: "For slot i - 1, either take it, which gives bonus[i - 1] + best[i - 2], or skip it, which gives best[i - 1]. Keep the larger."
3. **Base cases**: best[0] = 0 (no slots), best[1] = bonus[0].
4. **Order and answer**: fill i = 2, 3, ..., n; the answer is best[n].

```python
def best_bonus_table(bonus: list[int]) -> int:
    n = len(bonus)
    best = [0] * (n + 1)
    if n:
        best[1] = bonus[0]
    for i in range(2, n + 1):
        best[i] = max(best[i - 1], best[i - 2] + bonus[i - 1])
    return best[n]

assert best_bonus_table([40, 90, 60, 30, 80, 20]) == 180
```

| i | slot bonus | skip: best[i - 1] | take: best[i - 2] + bonus | best[i] |
| --- | --- | --- | --- | --- |
| 1 | 40 | | | 40 |
| 2 | 90 | 40 | 0 + 90 | 90 |
| 3 | 60 | 90 | 40 + 60 | 100 |
| 4 | 30 | 100 | 90 + 30 | 120 |
| 5 | 80 | 120 | 100 + 80 | 180 |
| 6 | 20 | 180 | 120 + 20 | 180 |

Each row reads only the two rows above it, so two variables are enough. This is **bottom-up** DP, and it is House Robber:

```python
def best_bonus(bonus: list[int]) -> int:
    two_back, one_back = 0, 0               # best[i - 2], best[i - 1]
    for x in bonus:
        two_back, one_back = one_back, max(one_back, two_back + x)
    return one_back

assert best_bonus([40, 90, 60, 30, 80, 20]) == 180
assert best_bonus([]) == 0
assert best_bonus([5] * 5_000) == 12_500   # no recursion, no limit
```

## The change request: fewest vouchers

Back to the greedy lesson's trap: vouchers of ₹10, ₹30 and ₹40, and a rider owed ₹60. Biggest-first gives three vouchers; 30 + 30 is two. Now solve it properly.

1. **State**: fewest[a] is the fewest vouchers that make exactly ₹a.
2. **Recurrence**: the last voucher used is some value v, so fewest[a] = 1 + the smallest fewest[a - v] over every voucher v ≤ a.
3. **Base**: fewest[0] = 0. Amounts that can't be made stay at "impossible".
4. **Order**: a = 1, 2, ..., target. The answer is fewest[target].

```python
def fewest_vouchers(values: list[int], target: int) -> int:
    IMPOSSIBLE = target + 1                 # more than any real answer could be
    fewest = [0] + [IMPOSSIBLE] * target
    for a in range(1, target + 1):
        for v in values:
            if v <= a and fewest[a - v] + 1 < fewest[a]:
                fewest[a] = fewest[a - v] + 1
    return fewest[target] if fewest[target] != IMPOSSIBLE else -1

assert fewest_vouchers([10, 30, 40], 60) == 2
assert fewest_vouchers([10, 30, 40], 25) == -1
assert fewest_vouchers([10, 30, 40], 0) == 0
```

Here the state is an **amount**, not a position, but it is still a line of numbers filled from small to large. Cost: O(target × number of values). This is Coin Change. The `IMPOSSIBLE` sentinel matters: return -1, not a huge number.

## A second change request: split a search query into dishes

Customers type without spaces on small phones: "paneertikkanaan". Search should check whether the text splits into dish words from the menu, and the same "can the rest be split?" question repeats for every way of cutting the start.

1. **State**: ok[i] is True when the first i characters split into menu words.
2. **Recurrence**: ok[i] is True if some j < i has ok[j] True and `text[j:i]` is a menu word.
3. **Base**: ok[0] = True (the empty start splits trivially).
4. **Order**: i = 1 to n; the answer is ok[n].

```python
def splits_into_dishes(text: str, menu: list[str]) -> bool:
    words = set(menu)
    longest = max(map(len, menu), default=0)
    ok = [True] + [False] * len(text)
    for i in range(1, len(text) + 1):
        for j in range(max(0, i - longest), i):     # no word is longer than `longest`
            if ok[j] and text[j:i] in words:
                ok[i] = True
                break
    return ok[len(text)]

menu = ["paneer", "tikka", "naan", "pan", "tikkanaan"]
assert splits_into_dishes("paneertikkanaan", menu)
assert not splits_into_dishes("paneertikkaroti", menu)
```

Note the prefix trick: a table of size n + 1, where ok[i] is about `text[:i]`. Mixing "position i" and "first i characters" is the most common off-by-one in DP. This is Word Break.

:::qa
? How do I know a problem is DP?
It asks for a count, a minimum, a maximum or a yes/no over choices, and the brute force solves the same smaller question many times. If a greedy rule has a counterexample, that is another hint.
? Top-down or bottom-up in an interview?
Whichever gets you to a correct answer faster; top-down with `@cache` is often quicker to write. Then offer the loop version: no recursion limit, and often O(1) space.
? What if the slots were in a circle, so the first and last count as neighbours?
Run the same thing twice, once without the first slot and once without the last, and take the larger. That is House Robber II.
? What is the difference between DP and backtracking?
Backtracking lists every answer; DP computes one number (a count or a best value) and relies on overlapping subproblems. If the question wants every combination, DP can't skip the listing.
:::

## When not to use it

- A greedy rule is provably right (Jump Game, interval scheduling): it is simpler and often O(n) without a table.
- The question wants every arrangement listed: backtracking.
- The subproblems don't repeat (each piece is solved once anyway, as in merge sort): caching adds nothing.

## Try it

:::exercise Say the state
Write the state sentence and the recurrence for each: (a) the number of ways a rider can climb a 10-step staircase taking 1 or 2 steps at a time; (b) the cheapest way to cover n days of deliveries with 1-day passes (₹30) and 7-day passes (₹150).
--- answer
(a) ways[i] is the number of ways to reach step i; ways[i] = ways[i - 1] + ways[i - 2], with ways[0] = ways[1] = 1. The answer is ways[10] = 89. (b) cost[i] is the cheapest way to cover the first i days; cost[i] = min(cost[i - 1] + 30, cost[max(0, i - 7)] + 150), with cost[0] = 0. The answer is cost[n].
:::

:::exercise Ways to pay a tip
Finish `ways_to_pay(notes, amount)`: return how many different **combinations** of notes (each value usable any number of times) add up to exactly `amount`. The order doesn't matter: 10 + 20 and 20 + 10 are the same way. Paying 0 has exactly one way: no notes.
--- starter python
```python
def ways_to_pay(notes: list[int], amount: int) -> int:
    ...   # your code
```
--- examples
```python
def test_thirty_rupees():
    """₹30 from ₹10 and ₹20: 10+10+10 or 10+20"""
    assert ways_to_pay([10, 20], 30) == 2
```
--- tests
```python
def test_order_does_not_matter():
    """₹100 from 10, 20 and 50: ten combinations, not the many more orderings"""
    assert ways_to_pay([10, 20, 50], 100) == 10

def test_zero_amount():
    """Nothing to pay: one way"""
    assert ways_to_pay([10, 20], 0) == 1

def test_impossible():
    """Odd amount from ₹2 notes only"""
    assert ways_to_pay([2], 3) == 0

def test_note_bigger_than_amount():
    """A ₹500 note can't help with ₹20"""
    assert ways_to_pay([500, 10], 20) == 1

def test_all_indian_notes_and_coins():
    """₹2,000 from 1, 2, 5, 10, 20, 50, 100, 200 and 500"""
    assert ways_to_pay([1, 2, 5, 10, 20, 50, 100, 200, 500], 2000) == 27_984_272_286
```
--- hint
State: ways[a] is the number of combinations that make ₹a. Base: ways[0] = 1.
--- hint
To count each combination once, put the notes in the **outer** loop and the amounts in the inner loop: `for note in notes: for a in range(note, amount + 1): ways[a] += ways[a - note]`. With amounts outside, you count orderings (10 + 20 and 20 + 10 separately).
--- answer
```python
def ways_to_pay(notes: list[int], amount: int) -> int:
    ways = [1] + [0] * amount
    for note in notes:
        for a in range(note, amount + 1):
            ways[a] += ways[a - note]
    return ways[amount]
```
:::

## Your toolbox

Added in this lesson:

- Overlapping subproblems: solve each once, top-down with `@cache` or bottom-up with a table.
- Say four things first: state, recurrence, base cases, order and answer.
- Take-or-skip with a gap: best[i] = max(best[i - 1], best[i - 2] + x); two variables are enough.
- Fewest items to make a total: 1 + min over the last item; return -1 for the impossible sentinel.
- Can a string be split: ok[i] over prefixes, a table of size n + 1.
- Counting combinations, not orderings: items in the outer loop.

## Interview notes

### What to say out loud

1. "The brute force tries every choice and solves the same subproblem again and again, so dynamic programming."
2. Say the state in one sentence before any code: "dp[i] is the most bonus from the first i slots."
3. Say the recurrence: "Either I take slot i and add dp[i - 2], or I skip it and keep dp[i - 1]; the larger wins."
4. "Base cases: dp[0] = 0 ...; the answer is dp[n]."
5. "I'll write it top-down with `@cache` first if that is quicker, then turn it into a loop to avoid the recursion limit; it only needs the last two values, so O(1) space."
6. Cost: "number of states times work per state."

### When to reach for it

- "How many ways", "the minimum cost", "the maximum total", "is it possible", over a sequence where each choice affects what comes next.
- Backtracking (week 6) would work but repeats the same subproblem many times: count the ways to climb 40 stairs and the same "ways from step 20" is computed millions of times.
- Greedy (week 5) looks tempting but has a counterexample, like coins [1, 3, 4] for amount 6.

### The four steps, every time

- **State:** one sentence. "dp[i] is the most money from houses 0 to i."
- **Recurrence:** how dp[i] comes from smaller states. "Rob house i (dp[i - 2] + nums[i]) or skip it (dp[i - 1]); take the larger."
- **Base cases:** the smallest states you can answer directly.
- **Order and answer:** fill from small to large; say which cell is the answer.

Write the state sentence before any code. Most wrong DP answers come from a state that was never said out loud.

### Top-down first, then bottom-up

Top-down: write the recurrence as a recursive function and cache it. It is the fastest way to a correct answer in an interview. Bottom-up: fill a table in order; no recursion limit, and often only the last two values are needed.

```python
from functools import cache

def climb_stairs_top_down(n: int) -> int:
    @cache
    def ways(i: int) -> int:                       # ways to reach step i
        if i <= 1:
            return 1
        return ways(i - 1) + ways(i - 2)
    return ways(n)

def climb_stairs(n: int) -> int:
    prev2, prev1 = 1, 1                            # ways(0), ways(1)
    for _ in range(2, n + 1):
        prev2, prev1 = prev1, prev1 + prev2
    return prev1

assert climb_stairs_top_down(5) == climb_stairs(5) == 8
assert climb_stairs(40) == 165_580_141

def min_cost_climbing_stairs(cost: list[int]) -> int:
    a, b = 0, 0                                    # cheapest cost to stand on step i - 2, i - 1
    for i in range(2, len(cost) + 1):
        a, b = b, min(b + cost[i - 1], a + cost[i - 2])
    return b

assert min_cost_climbing_stairs([10, 15, 20]) == 15
assert min_cost_climbing_stairs([1, 100, 1, 1, 1, 100, 1, 1, 100, 1]) == 6
```

### Traced example: House Robber

nums = [2, 7, 9, 3, 1]. State: best[i] is the most money from houses 0 to i without robbing two neighbours.

best[0] = 2. best[1] = max(2, 7) = 7. best[2] = max(best[1], best[0] + 9) = max(7, 11) = 11. best[3] = max(11, 7 + 3) = 11. best[4] = max(11, 11 + 1) = 12. Answer 12 (houses 0, 2 and 4). Only the last two values are used, so two variables are enough.

House Robber II puts the houses in a circle, so the first and last are neighbours. Run the same thing twice, once without the first house and once without the last, and take the larger.

```python
def rob(nums: list[int]) -> int:
    prev2, prev1 = 0, 0
    for x in nums:
        prev2, prev1 = prev1, max(prev1, prev2 + x)
    return prev1

def rob_circle(nums: list[int]) -> int:
    if len(nums) == 1:
        return nums[0]
    return max(rob(nums[1:]), rob(nums[:-1]))

assert rob([2, 7, 9, 3, 1]) == 12
assert rob_circle([2, 3, 2]) == 3 and rob_circle([1, 2, 3, 1]) == 4
```

### "Minimum over choices": Coin Change

State: dp[a] is the fewest coins that make amount a. Recurrence: dp[a] = 1 + min(dp[a - c]) over coins c that fit. This is where greedy fails and DP does not.

```python
def coin_change(coins: list[int], amount: int) -> int:
    INF = amount + 1                               # more coins than could ever be needed
    dp = [0] + [INF] * amount
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
    return dp[amount] if dp[amount] != INF else -1

assert coin_change([1, 3, 4], 6) == 2              # 3 + 3; greedy would take 4 + 1 + 1
assert coin_change([2], 3) == -1 and coin_change([1], 0) == 0
```

### "Can the prefix be completed": Decode Ways and Word Break

Both read a string left to right. dp[i] is about the first i characters, and the recurrence looks back one or more characters.

```python
def num_decodings(s: str) -> int:
    """dp[i] = ways to decode s[:i]. A '0' cannot stand alone; '10' to '26' can pair."""
    prev2, prev1 = 1, 1 if s[0] != "0" else 0      # dp[0], dp[1]
    for i in range(2, len(s) + 1):
        cur = prev1 if s[i - 1] != "0" else 0
        if 10 <= int(s[i - 2:i]) <= 26:
            cur += prev2
        prev2, prev1 = prev1, cur
    return prev1

assert num_decodings("12") == 2 and num_decodings("226") == 3 and num_decodings("06") == 0

def word_break(s: str, words: list[str]) -> bool:
    """ok[i] = s[:i] can be split into dictionary words."""
    vocab, longest = set(words), max(map(len, words))
    ok = [True] + [False] * len(s)
    for i in range(1, len(s) + 1):
        for j in range(max(0, i - longest), i):    # only look back as far as the longest word
            if ok[j] and s[j:i] in vocab:
                ok[i] = True
                break
    return ok[len(s)]

assert word_break("leetcode", ["leet", "code"]) and word_break("applepenapple", ["apple", "pen"])
assert not word_break("catsandog", ["cats", "dog", "sand", "and", "cat"])
```

### Expand around centre: Longest Palindromic Substring

It sits in the DP list because a 2-D table works (is s[i:j] a palindrome), but expanding from each of the 2n - 1 centres is simpler, O(n^2) time and O(1) space. Say both.

```python
def longest_palindrome(s: str) -> str:
    best = ""
    for centre in range(2 * len(s) - 1):
        lo, hi = centre // 2, centre // 2 + centre % 2   # odd and even centres
        while lo >= 0 and hi < len(s) and s[lo] == s[hi]:
            lo, hi = lo - 1, hi + 1
        if hi - lo - 1 > len(best):
            best = s[lo + 1:hi]
    return best

assert longest_palindrome("babad") in ("bab", "aba") and longest_palindrome("cbbd") == "bb"
```

### Complexity to say out loud

- Number of states times work per state. Stairs and robber: O(n) time, O(1) space with two variables.
- Coin change: O(amount * coins). Word break: O(n * longest word) lookups, each slicing up to that length.

### Bugs that cost people the round

- No state sentence, so the recurrence quietly mixes "up to i" and "ending at i".
- Off-by-one between dp over positions and dp over prefixes (dp[i] for s[:i] needs a size n + 1 table).
- Recursion without a cache: exponential time. With a cache on deep input: Python's recursion limit. Convert to bottom-up.
- Using a huge sentinel like `float("inf")` and then returning it instead of -1.

### Order to solve this week

Climbing Stairs, Min Cost Climbing Stairs, House Robber, House Robber II, Longest Palindromic Substring, Decode Ways, Coin Change, Word Break. Stretch: Longest Increasing Subsequence (O(n^2) DP first, then O(n log n) with binary search).
