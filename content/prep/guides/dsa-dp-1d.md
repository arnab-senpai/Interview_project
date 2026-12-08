---
id: dsa-dp-1d
title: "Dynamic programming, 1-D"
track: dsa
kind: primer
patternId: dp-1d
minutes: 40
summary: "When the answer at position i depends on a few earlier answers: say what dp[i] means in one sentence, write the recurrence, then fill a table (or two variables) from the base cases up."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., chapter 14: Dynamic programming" }
  - { title: "Python docs, functools.cache", url: "https://docs.python.org/3/library/functools.html#functools.cache" }
  - { title: "LeetCode 198, House Robber", url: "https://leetcode.com/problems/house-robber/" }
  - { title: "LeetCode 322, Coin Change", url: "https://leetcode.com/problems/coin-change/" }
lastVerified: 2026-12-08
---

## When to reach for it

- "How many ways", "the minimum cost", "the maximum total", "is it possible", over a sequence where each choice affects what comes next.
- Backtracking (week 6) would work but repeats the same subproblem many times: count the ways to climb 40 stairs and the same "ways from step 20" is computed millions of times.
- Greedy (week 5) looks tempting but has a counterexample, like coins [1, 3, 4] for amount 6.

## The four steps, every time

- **State:** one sentence. "dp[i] is the most money from houses 0 to i."
- **Recurrence:** how dp[i] comes from smaller states. "Rob house i (dp[i - 2] + nums[i]) or skip it (dp[i - 1]); take the larger."
- **Base cases:** the smallest states you can answer directly.
- **Order and answer:** fill from small to large; say which cell is the answer.

Write the state sentence before any code. Most wrong DP answers come from a state that was never said out loud.

## Top-down first, then bottom-up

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

## Traced example: House Robber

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

## "Minimum over choices": Coin Change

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

## "Can the prefix be completed": Decode Ways and Word Break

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

## Expand around centre: Longest Palindromic Substring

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

## Complexity to say out loud

- Number of states times work per state. Stairs and robber: O(n) time, O(1) space with two variables.
- Coin change: O(amount * coins). Word break: O(n * longest word) lookups, each slicing up to that length.

## Bugs that cost people the round

- No state sentence, so the recurrence quietly mixes "up to i" and "ending at i".
- Off-by-one between dp over positions and dp over prefixes (dp[i] for s[:i] needs a size n + 1 table).
- Recursion without a cache: exponential time. With a cache on deep input: Python's recursion limit. Convert to bottom-up.
- Using a huge sentinel like `float("inf")` and then returning it instead of -1.

## Order to solve this week

Climbing Stairs, Min Cost Climbing Stairs, House Robber, House Robber II, Longest Palindromic Substring, Decode Ways, Coin Change, Word Break. Stretch: Longest Increasing Subsequence (O(n^2) DP first, then O(n log n) with binary search).
