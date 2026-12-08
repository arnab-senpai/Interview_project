---
id: dsa-backtracking
title: "Backtracking"
track: dsa
kind: primer
patternId: backtracking
minutes: 35
summary: "When the answer is every combination, permutation, subset or path: build a candidate one choice at a time, recurse, then undo the choice. Prune as early as you can."
sources:
  - { title: "Steven Skiena, The Algorithm Design Manual, 3rd ed., section 9.1: Backtracking", url: "https://www.algorist.com/" }
  - { title: "LeetCode 78, Subsets", url: "https://leetcode.com/problems/subsets/" }
  - { title: "LeetCode 79, Word Search", url: "https://leetcode.com/problems/word-search/" }
lastVerified: 2026-12-08
---

## When to reach for it

- The question says "all": all subsets, all permutations, all combinations that sum to a target, all ways to partition a string.
- Or "does any arrangement exist": place N queens, find a word in a grid, solve a Sudoku.
- Input is small (n up to about 15 to 20). The output itself can be exponential, so no faster algorithm exists; the work is in pruning.

If the question asks for a count or a best value instead of the list itself, and choices overlap, think dynamic programming (week 8) first.

## The one template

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

## Subsets and combinations: a start index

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

## Duplicates in the input: sort, then skip equal siblings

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

## Permutations: a used set instead of a start index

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

## Traced example: Word Search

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

## Palindrome partitioning: the choice is "where to cut"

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

## Complexity to say out loud

- Subsets: 2^n subsets, each copied in O(n): O(n * 2^n).
- Permutations: n! of them, O(n * n!).
- Word Search: O(rows * cols * 3^L) for a word of length L (after the first step each cell has at most 3 unvisited neighbours).
- Space: O(depth) for the recursion and path, plus the output.

## Bugs that cost people the round

- Appending `path` instead of `path.copy()`: every result becomes the same empty list at the end.
- Forgetting to undo one piece of state (the `used` flag, the grid mark).
- `go(i + 1)` versus `go(i)` versus `go(start + 1)`: reuse allowed is `i`, no reuse is `i + 1`, and `start + 1` is a bug.
- Duplicate skipping with `i > 0` instead of `i > start`, which drops valid answers like [2, 2].

## Order to solve this week

Subsets, Combination Sum, Permutations, Subsets II, Word Search, Palindrome Partitioning. Stretch: Letter Combinations of a Phone Number, N-Queens.
