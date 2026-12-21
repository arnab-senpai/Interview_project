---
id: dsa-backtracking
title: "Backtracking, on Thali's combo builder"
track: dsa
kind: primer
format: lesson
patternId: backtracking
minutes: 50
summary: "When the answer is every combination, permutation, subset or path: build a candidate one choice at a time, recurse, then undo the choice, and prune as early as you can. Learned on Thali's build-your-own combo screen, voucher combos and a rider's drop order."
sources:
  - { title: "Steven Skiena, The Algorithm Design Manual, 3rd ed., section 9.1: Backtracking", url: "https://www.algorist.com/" }
  - { title: "LeetCode 78, Subsets", url: "https://leetcode.com/problems/subsets/" }
  - { title: "LeetCode 79, Word Search", url: "https://leetcode.com/problems/word-search/" }
  - { title: "Thali, its restaurants and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need the recursion lesson from week 3 (a function that calls itself on a smaller problem, and the base case that stops it) and lists. About 50 minutes with the exercises.

## The situation: every combo under ₹300

Thali is adding a "build your thali" screen. A restaurant lists add-ons: Raita ₹40, Papad ₹20, Gulab jamun ₹60, Lassi ₹80. The screen should list **every** combination of add-ons a customer could pick, so the restaurant can price the popular ones as a set.

With four add-ons that is 16 combinations, counting "none". Next month a restaurant will list 12.

:::think
Before reading on: how would you write this with loops for exactly 3 add-ons? Now the number of add-ons changes per restaurant. Why do loops stop working, and what shape is the set of all choices if you draw it?
:::

## The obvious fix, and why it hurts

With three add-ons, three nested loops, one per add-on, each choosing "out" or "in":

```python
def combos_three(addons: list[str]) -> list[list[str]]:
    out = []
    for a in (False, True):
        for b in (False, True):
            for c in (False, True):
                out.append([name for name, take in zip(addons, (a, b, c)) if take])
    return out

assert len(combos_three(["Raita", "Papad", "Lassi"])) == 8
```

You would need one loop per add-on, and you can't write a different number of nested loops for each restaurant. Worse, when a later rule says "stop once the combo is over budget", loops give you no clean place to stop a whole branch early.

## The idea: walk a tree of choices, and undo as you come back

Draw the choices as a tree. At the top, nothing is chosen. Each level decides one more thing. A leaf, or any node, depending on the question, is one answer. **Backtracking** walks that tree depth first with one shared `path`:

1. **choose**: add one option to `path`;
2. **explore**: recurse to make the next decision;
3. **un-choose**: remove it again, so `path` is ready for the next sibling.

An analogy: exploring a building's corridors with a ball of string. You walk forward, and at a dead end you wind the string back to the last junction and try the next door. You never need a second copy of yourself.

For combos, a `start` index says "only consider add-ons after the last one I picked", so {Raita, Lassi} and {Lassi, Raita} are not both made. Every node of the tree is a valid combo.

```python
def combos(addons: list[str]) -> list[list[str]]:
    res: list[list[str]] = []
    path: list[str] = []

    def go(start: int) -> None:
        res.append(path.copy())              # every node is a combo; copy, path keeps changing
        for i in range(start, len(addons)):
            path.append(addons[i])           # choose
            go(i + 1)                        # explore: only later add-ons
            path.pop()                       # un-choose

    go(0)
    return res

menu = ["Raita", "Papad", "Lassi"]
assert combos(menu) == [[], ["Raita"], ["Raita", "Papad"], ["Raita", "Papad", "Lassi"],
                        ["Raita", "Lassi"], ["Papad"], ["Papad", "Lassi"], ["Lassi"]]
assert len(combos(["Raita", "Papad", "Gulab jamun", "Lassi"])) == 16
```

The order of `res` is the order the tree is walked: Raita, then Raita + Papad, then Raita + Papad + Lassi, back up, Raita + Lassi, back up to the top, Papad...

### The bug everyone makes once

```python
def combos_buggy(addons: list[str]) -> list[list[str]]:
    res, path = [], []

    def go(start: int) -> None:
        res.append(path)                     # the same list object every time
        for i in range(start, len(addons)):
            path.append(addons[i]); go(i + 1); path.pop()

    go(0)
    return res

assert combos_buggy(["Raita", "Papad"]) == [[], [], [], []]   # all point to path, now empty
```

`res` holds four references to one list, which is empty by the end. Always append `path.copy()`.

## The change request: combos that use up a voucher exactly

Thali gives a ₹100 voucher that must be spent exactly on add-ons, and a customer **may take the same add-on more than once** (two papads). List every way.

Two changes to the tree:

- reuse allowed: recurse with `i`, not `i + 1`;
- **prune**: sort the prices; once a price is more than what is left, every later price is too, so `break` out of the loop and skip that whole part of the tree.

```python
def voucher_combos(prices: list[int], target: int) -> list[list[int]]:
    prices = sorted(prices)
    res, path = [], []

    def go(start: int, left: int) -> None:
        if left == 0:
            res.append(path.copy())
            return
        for i in range(start, len(prices)):
            if prices[i] > left:
                break                        # sorted: everything after is too big as well
            path.append(prices[i])
            go(i, left - prices[i])          # i, not i + 1: the same add-on again is fine
            path.pop()

    go(0, target)
    return res

assert voucher_combos([40, 20, 60, 80], 100) == [[20, 20, 20, 20, 20], [20, 20, 20, 40],
                                                 [20, 20, 60], [20, 40, 40], [20, 80], [40, 60]]
```

Without the `break` (with a `continue`, or no check at all until `left` goes negative), the tree explores many more dead branches. Pruning doesn't change the worst case, but on real inputs it is the difference between instant and slow, and interviewers ask "where do you prune?"

## A second change request: a menu with repeats

A restaurant's add-on list has two Papads at ₹20 (one plain, one masala, same price), and each listed item can be taken **at most once**. The voucher screen should not show [20, 80] twice.

Sort first. Then, at one level of the tree, if this price equals the previous one **at the same level** (`i > start`), the same value was already tried in this position, so skip it. A deeper level may still use the second 20 right after the first: that is [20, 20, ...], a different combo.

```python
def unique_sums(prices: list[int], target: int) -> list[list[int]]:
    prices = sorted(prices)
    res, path = [], []

    def go(start: int, left: int) -> None:
        if left == 0:
            res.append(path.copy())
            return
        for i in range(start, len(prices)):
            if i > start and prices[i] == prices[i - 1]:
                continue                     # same value, same position: already tried
            if prices[i] > left:
                break
            path.append(prices[i])
            go(i + 1, left - prices[i])      # each listed item at most once
            path.pop()

    go(0, target)
    return res

assert unique_sums([20, 20, 40, 60, 80], 100) == [[20, 20, 60], [20, 80], [40, 60]]
```

`i > 0` instead of `i > start` is the classic slip: it would also skip the second 20 at the deeper level and lose [20, 20, 60].

## A third change request: the order of a rider's drops

A rider in Kolkata picks up 4 orders at once and wants to try every order of drops to find the shortest route. Order matters now, so a `start` index is wrong: after dropping at C, A is still a valid next stop. Use a `used` list instead and undo **both** pieces of state.

```python
def drop_orders(stops: list[str]) -> list[list[str]]:
    res, path, used = [], [], [False] * len(stops)

    def go() -> None:
        if len(path) == len(stops):
            res.append(path.copy())
            return
        for i, stop in enumerate(stops):
            if used[i]:
                continue
            used[i] = True; path.append(stop)
            go()
            path.pop(); used[i] = False      # undo both

    go()
    return res

orders = drop_orders(["A", "B", "C"])
assert len(orders) == 6 and orders[0] == ["A", "B", "C"] and orders[-1] == ["C", "B", "A"]
assert len(drop_orders(["A", "B", "C", "D"])) == 24
```

4 stops is 24 orders; 10 stops is 3,628,800. That is why real route planners don't do this, and why the interview version always has small n.

:::qa
? How do I know a problem is backtracking?
It asks for **all** of something (subsets, orders, ways to split, paths), or whether **any** arrangement works, and n is small, around 20 or less. If it asks only for a count or the best value, check dynamic programming first.
? `start` index or `used` list?
`start` when order doesn't matter (combos, subsets): it stops the same set being made twice. `used` when order matters (permutations, routes).
? `go(i)` or `go(i + 1)`?
`go(i)` when the same item may be reused, `go(i + 1)` when each item is used at most once. `go(start + 1)` is a bug: it ignores which item you just took.
? Why not build a new list at each call, like `go(path + [x])`, and skip the undo?
That works and is easier to get right, but it copies the path at every node. The shared path with append and pop is the standard answer; either is fine if you say the cost.
:::

## When not to use it

- Only a count or the best total is asked and sub-problems repeat (number of ways to pay ₹100, fewest coins): dynamic programming, week 8.
- n is large (hundreds): the output alone is too big; look for a greedy or DP idea, or check whether the question really wants all of them.
- One combination of fixed size 2 or 3 (two items that sum to X): hashing or two pointers, not a search tree.

## Try it

:::exercise Start index or used list?
For each, say `start` index or `used` list, and `go(i)` or `go(i + 1)`: (a) every way to pick 3 riders out of 8 for a night shift; (b) every 4-digit PIN from the digits 1 to 6 with no digit repeated; (c) every way to make ₹50 from ₹10 and ₹20 vouchers, reusing vouchers.
--- answer
(a) `start` index, `go(i + 1)`: a team of riders is a set, and a rider can't be picked twice. Stop when the path has 3. (b) `used` list: order matters (1234 is not 4321) and no repeats. Stop at length 4. (c) `start` index, `go(i)`: order doesn't matter (10 + 20 + 20 is the same as 20 + 10 + 20) and reuse is allowed.
:::

:::exercise Set meals for a voucher
Finish `set_meals(prices, target)`: `prices` lists a restaurant's dishes by price; two dishes can have the same price, and each listed dish can be used **at most once**. Return every different combination of prices that adds up to exactly `target`, each combination in increasing order, and the list of combinations sorted. Two combinations with the same prices count once.
--- starter python
```python
def set_meals(prices: list[int], target: int) -> list[list[int]]:
    ...   # your code
```
--- examples
```python
def test_two_ways():
    """Dishes at 100, 150, 50, 200, 100 and a ₹250 voucher"""
    assert set_meals([100, 150, 50, 200, 100], 250) == [[50, 100, 100], [50, 200], [100, 150]]
```
--- tests
```python
def test_no_way():
    """Nothing adds up to 30"""
    assert set_meals([20, 40], 30) == []

def test_each_dish_once():
    """One ₹40 dish can't be used twice for ₹80"""
    assert set_meals([40], 80) == []

def test_one_dish_exactly():
    """A single dish equal to the voucher"""
    assert set_meals([90, 60], 60) == [[60]]

def test_many_equal_prices():
    """Twenty ₹10 dishes and a ₹50 voucher: one combination, not thousands"""
    assert set_meals([10] * 20, 50) == [[10, 10, 10, 10, 10]]

def test_input_not_changed():
    """The caller's list keeps its order"""
    p = [30, 10, 20]
    set_meals(p, 30)
    assert p == [30, 10, 20]

def test_bigger_menu():
    """A 24-dish menu with repeats"""
    menu = [10, 20, 30, 40, 50, 60] * 4
    out = set_meals(menu, 60)
    assert out[0] == [10, 10, 10, 10, 20] and [60] in out and len(out) == len({tuple(c) for c in out})
```
--- hint
It is the voucher combos with two changes: each dish once (recurse with `i + 1`), and skip a price equal to the previous one at the same level (`i > start`). Sort a copy first.
--- hint
Sorting also lets you `break` as soon as a price is more than what is left.
--- answer
```python
def set_meals(prices: list[int], target: int) -> list[list[int]]:
    prices = sorted(prices)
    res: list[list[int]] = []
    path: list[int] = []

    def go(start: int, left: int) -> None:
        if left == 0:
            res.append(path.copy())
            return
        for i in range(start, len(prices)):
            if i > start and prices[i] == prices[i - 1]:
                continue
            if prices[i] > left:
                break
            path.append(prices[i])
            go(i + 1, left - prices[i])
            path.pop()

    go(0, target)
    return res
```
:::

## Your toolbox

Added in this lesson:

- All combinations, orders or paths with small n: backtrack, choose, explore, un-choose, with one shared `path`.
- Append `path.copy()`.
- Sets: a `start` index; orders: a `used` list (undo both pieces of state).
- Reuse allowed: `go(i)`; at most once: `go(i + 1)`.
- Repeats in the input: sort, then skip equal values at the same level (`i > start`).
- Prune: sort, and `break` once a choice can't fit.

## Interview notes

### What to say out loud

1. "The question asks for all of them, and n is small, so I'll backtrack: choose, explore, un-choose."
2. Name the three decisions: "One choice is ...; the path is complete when ...; I avoid making the same set twice with a start index (or, for orderings, a used set)."
3. "I append `path.copy()`, not `path`, because path keeps changing."
4. Point at the pruning: "Sorted, so once a value is too big, every later one is too; I break."
5. Give the size: "2^n subsets or n! orderings, so O(n · 2^n) or O(n · n!), and recursion depth n."

### When to reach for it

- The question says "all": all subsets, all permutations, all combinations that sum to a target, all ways to partition a string.
- Or "does any arrangement exist": place N queens, find a word in a grid, solve a Sudoku.
- Input is small (n up to about 15 to 20). The output itself can be exponential, so no faster algorithm exists; the work is in pruning.

If the question asks for a count or a best value instead of the list itself, and choices overlap, think dynamic programming (week 8) first.

### The one template

Every backtracking solution has the same shape: a `path` being built, a function that tries each next choice, and an undo after each recursive call.

```python
def backtrack_template(choices_for, is_complete, start_state):
    results = []
    path = []

    def go(state):
        if is_complete(state, path):
            results.append(path.copy())      # copy: path keeps changing after this
            return
        for choice, next_state in choices_for(state, path):
            path.append(choice)              # choose
            go(next_state)                   # explore
            path.pop()                       # un-choose

    go(start_state)
    return results
```

Three questions decide every problem: what is one choice, when is the path complete, and what stops me from making the same set twice (usually a `start` index).

### Subsets and combinations: a start index

For subsets, every node of the recursion is an answer. Passing `start` means each element is only considered after the ones before it, so {1, 2} and {2, 1} are not both made.

```python
def subsets(nums: list[int]) -> list[list[int]]:
    res, path = [], []

    def go(start: int) -> None:
        res.append(path.copy())                  # every node is a subset
        for i in range(start, len(nums)):
            path.append(nums[i])
            go(i + 1)
            path.pop()

    go(0)
    return res

assert sorted(map(sorted, subsets([1, 2, 3]))) == sorted(
    [[], [1], [2], [3], [1, 2], [1, 3], [2, 3], [1, 2, 3]])

def combination_sum(candidates: list[int], target: int) -> list[list[int]]:
    """Each number may be reused: recurse with i, not i + 1."""
    candidates = sorted(candidates)
    res, path = [], []

    def go(start: int, remaining: int) -> None:
        if remaining == 0:
            res.append(path.copy())
            return
        for i in range(start, len(candidates)):
            if candidates[i] > remaining:
                break                            # sorted, so every later one is too big: prune
            path.append(candidates[i])
            go(i, remaining - candidates[i])
            path.pop()

    go(0, target)
    return res

assert combination_sum([2, 3, 6, 7], 7) == [[2, 2, 3], [7]]
```

### Duplicates in the input: sort, then skip equal siblings

Subsets II has `[1, 2, 2]`. Sort first. At one level of the recursion, if `nums[i] == nums[i - 1]` and `i > start`, the same value was already tried at this position, so skip it. `i > start` matters: using the second 2 right after the first 2 is allowed, because that is a deeper level.

```python
def subsets_with_dup(nums: list[int]) -> list[list[int]]:
    nums = sorted(nums)
    res, path = [], []

    def go(start: int) -> None:
        res.append(path.copy())
        for i in range(start, len(nums)):
            if i > start and nums[i] == nums[i - 1]:
                continue                         # same value, same position: already done
            path.append(nums[i])
            go(i + 1)
            path.pop()

    go(0)
    return res

assert subsets_with_dup([1, 2, 2]) == [[], [1], [1, 2], [1, 2, 2], [2], [2, 2]]
```

### Permutations: a used set instead of a start index

Order matters now, so every unused element is a valid next choice.

```python
def permutations(nums: list[int]) -> list[list[int]]:
    res, path, used = [], [], [False] * len(nums)

    def go() -> None:
        if len(path) == len(nums):
            res.append(path.copy())
            return
        for i, x in enumerate(nums):
            if used[i]:
                continue
            used[i] = True
            path.append(x)
            go()
            path.pop()
            used[i] = False                      # undo both pieces of state

    go()
    return res

assert len(permutations([1, 2, 3])) == 6 and [3, 2, 1] in permutations([1, 2, 3])
```

### Traced example: Word Search

Find "SEE" in the grid below, moving up, down, left or right, never reusing a cell.

```
A B C E
S F C S
A D E E
```

Start at every cell. From (1, 3) 'S': neighbours are (0, 3) 'E', (2, 3) 'E', (1, 2) 'C'. Try (0, 3): path "SE", need 'E' next; its neighbours are (0, 2) 'C' and (1, 3), which is in use. Dead end, so un-mark (0, 3) and try (2, 3): path "SE", neighbour (2, 2) 'E' matches. Found. Marking the cell in the grid (`#`) and restoring it afterwards is the "un-choose" step here.

```python
def exist(board: list[list[str]], word: str) -> bool:
    rows, cols = len(board), len(board[0])

    def go(r: int, c: int, k: int) -> bool:
        if k == len(word):
            return True
        if not (0 <= r < rows and 0 <= c < cols) or board[r][c] != word[k]:
            return False
        board[r][c] = "#"                        # choose: mark as used
        found = any(go(r + dr, c + dc, k + 1) for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        board[r][c] = word[k]                    # un-choose: restore
        return found

    return any(go(r, c, 0) for r in range(rows) for c in range(cols))

grid = [list("ABCE"), list("SFCS"), list("ADEE")]
assert exist(grid, "SEE") and exist(grid, "ABCCED") and not exist(grid, "ABCB")
assert grid[0] == list("ABCE")                   # the board is left as we found it
```

### Palindrome partitioning: the choice is "where to cut"

Each choice is the end of the next piece. Only recurse when the piece is a palindrome; that check is the pruning.

```python
def partition(s: str) -> list[list[str]]:
    res, path = [], []

    def go(start: int) -> None:
        if start == len(s):
            res.append(path.copy())
            return
        for end in range(start + 1, len(s) + 1):
            piece = s[start:end]
            if piece == piece[::-1]:
                path.append(piece)
                go(end)
                path.pop()

    go(0)
    return res

assert partition("aab") == [["a", "a", "b"], ["aa", "b"]]
```

### Complexity to say out loud

- Subsets: 2^n subsets, each copied in O(n): O(n * 2^n).
- Permutations: n! of them, O(n * n!).
- Word Search: O(rows * cols * 3^L) for a word of length L (after the first step each cell has at most 3 unvisited neighbours).
- Space: O(depth) for the recursion and path, plus the output.

### Bugs that cost people the round

- Appending `path` instead of `path.copy()`: every result becomes the same empty list at the end.
- Forgetting to undo one piece of state (the `used` flag, the grid mark).
- `go(i + 1)` versus `go(i)` versus `go(start + 1)`: reuse allowed is `i`, no reuse is `i + 1`, and `start + 1` is a bug.
- Duplicate skipping with `i > 0` instead of `i > start`, which drops valid answers like [2, 2].

### Order to solve this week

Subsets, Combination Sum, Permutations, Subsets II, Word Search, Palindrome Partitioning. Stretch: Letter Combinations of a Phone Number, N-Queens.
