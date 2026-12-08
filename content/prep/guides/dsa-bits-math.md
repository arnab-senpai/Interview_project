---
id: dsa-bits-math
title: "Bits, math and matrices"
track: dsa
kind: primer
patternId: bits-math
minutes: 25
summary: "A short toolbox: XOR cancels pairs, n & (n - 1) drops the lowest set bit, shifting walks bits; fast power halves the exponent; and matrix questions are index arithmetic done carefully in place."
sources:
  - { title: "Henry S. Warren, Hacker's Delight, 2nd ed. (Addison-Wesley, 2012), chapter 2: basics" }
  - { title: "Python docs, int.bit_count and bitwise operations", url: "https://docs.python.org/3/library/stdtypes.html#int.bit_count" }
  - { title: "LeetCode 136, Single Number", url: "https://leetcode.com/problems/single-number/" }
lastVerified: 2026-12-08
---

## When to reach for it

- "Every element appears twice except one", "find the missing number", "O(1) extra space": XOR.
- Count, reverse or test bits of a number.
- Powers and big exponents: fast exponentiation.
- Rotate, spiral or zero a matrix in place: careful index arithmetic, no clever algorithm.

These are rarely the main question at SDE-2 level, but they show up as warm-ups and as one step inside bigger problems. Learn the five facts below and move on.

## Five facts

- `a ^ a == 0` and `a ^ 0 == a`, and XOR is order-free, so XOR of a list cancels every pair.
- `n & (n - 1)` clears the lowest set bit; looping it counts set bits in as many steps as there are ones.
- `n & -n` keeps only the lowest set bit.
- `(n >> i) & 1` reads bit i; `n | (1 << i)` sets it.
- Python integers have no fixed width. For "32-bit" questions, mask with `& 0xFFFFFFFF` and convert back to signed by hand.

```python
from functools import reduce
from operator import xor

def single_number(nums: list[int]) -> int:
    return reduce(xor, nums, 0)                    # pairs cancel, the single one is left

def missing_number(nums: list[int]) -> int:
    return reduce(xor, range(len(nums) + 1), 0) ^ reduce(xor, nums, 0)

def hamming_weight(n: int) -> int:
    count = 0
    while n:
        n &= n - 1                                 # drop the lowest set bit
        count += 1
    return count

def count_bits(n: int) -> list[int]:
    out = [0] * (n + 1)
    for i in range(1, n + 1):
        out[i] = out[i >> 1] + (i & 1)             # i has the bits of i // 2, plus its last bit
    return out

def reverse_bits(n: int) -> int:
    out = 0
    for _ in range(32):
        out = (out << 1) | (n & 1)
        n >>= 1
    return out

assert single_number([4, 1, 2, 1, 2]) == 4
assert missing_number([3, 0, 1]) == 2
assert hamming_weight(0b1011) == 3 == (0b1011).bit_count()
assert count_bits(5) == [0, 1, 1, 2, 1, 2]
assert reverse_bits(0b00000010100101000001111010011100) == 964176192
```

## Adding without +: 32-bit masks in Python

Sum of Two Integers: XOR adds without carries, AND then shift gives the carries; repeat until no carry. In Python, mask to 32 bits each round, or negative numbers loop forever.

```python
def get_sum(a: int, b: int) -> int:
    MASK, MAX = 0xFFFFFFFF, 0x7FFFFFFF
    while b & MASK:
        a, b = (a ^ b) & MASK, ((a & b) << 1) & MASK
    a &= MASK
    return a if a <= MAX else ~(a ^ MASK)          # back to a signed Python int

assert get_sum(1, 2) == 3 and get_sum(-2, 3) == 1 and get_sum(-5, -7) == -12
```

## Fast power

x^n by halving n: x^10 = (x^5)^2, x^5 = x * (x^2)^2. O(log n) multiplications. Negative n is 1 / x^-n.

```python
def my_pow(x: float, n: int) -> float:
    if n < 0:
        x, n = 1 / x, -n
    result = 1.0
    while n:
        if n & 1:
            result *= x
        x *= x
        n >>= 1
    return result

assert my_pow(2.0, 10) == 1024.0 and abs(my_pow(2.0, -2) - 0.25) < 1e-12
```

## Matrices in place

Rotate Image by 90 degrees clockwise: transpose (swap across the diagonal), then reverse each row. Spiral Matrix: walk the outer ring with four shrinking bounds. Set Matrix Zeroes in O(1) space: use the first row and column as the markers, with one extra flag for the first column.

```python
def rotate(m: list[list[int]]) -> None:
    n = len(m)
    for i in range(n):
        for j in range(i + 1, n):
            m[i][j], m[j][i] = m[j][i], m[i][j]    # transpose
    for row in m:
        row.reverse()

def spiral_order(m: list[list[int]]) -> list[int]:
    out = []
    top, bottom, left, right = 0, len(m) - 1, 0, len(m[0]) - 1
    while top <= bottom and left <= right:
        out += [m[top][c] for c in range(left, right + 1)]
        out += [m[r][right] for r in range(top + 1, bottom + 1)]
        if top < bottom:
            out += [m[bottom][c] for c in range(right - 1, left - 1, -1)]
        if left < right:
            out += [m[r][left] for r in range(bottom - 1, top, -1)]
        top, bottom, left, right = top + 1, bottom - 1, left + 1, right - 1
    return out

def set_zeroes(m: list[list[int]]) -> None:
    rows, cols = len(m), len(m[0])
    first_col_zero = any(m[r][0] == 0 for r in range(rows))
    for r in range(rows):
        for c in range(1, cols):
            if m[r][c] == 0:
                m[r][0] = m[0][c] = 0              # mark row r and column c
    for r in range(rows - 1, -1, -1):              # bottom-up so row 0's marks are read last
        for c in range(cols - 1, 0, -1):
            if m[r][0] == 0 or m[0][c] == 0:
                m[r][c] = 0
        if first_col_zero:
            m[r][0] = 0

img = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
rotate(img)
assert img == [[7, 4, 1], [8, 5, 2], [9, 6, 3]]
assert spiral_order([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]
grid = [[0, 1, 2, 0], [3, 4, 5, 2], [1, 3, 1, 5]]
set_zeroes(grid)
assert grid == [[0, 0, 0, 0], [0, 4, 5, 0], [0, 3, 1, 0]]
```

## Bugs that cost people the round

- Python's unbounded ints in 32-bit questions: masks are needed, and `~` gives a negative number.
- Spiral matrix on a single row or column: walking back over the same cells. The `top < bottom` and `left < right` checks stop it.
- Set Matrix Zeroes: overwriting the marker row before reading it.

## Order to solve this week

Single Number, Number of 1 Bits, Counting Bits, Reverse Bits. Stretch: Missing Number, Sum of Two Integers, Pow(x, n), Rotate Image, Spiral Matrix, Set Matrix Zeroes.
