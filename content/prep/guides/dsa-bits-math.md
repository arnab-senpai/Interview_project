---
id: dsa-bits-math
title: "Bits, math and matrices, on Thali's dish tags and payment log"
track: dsa
kind: primer
format: lesson
patternId: bits-math
minutes: 40
summary: "A short toolbox: a number as a row of on/off flags, XOR cancels pairs, n & (n - 1) drops the lowest set bit, n & -n keeps it; fast power halves the exponent; matrix questions are index arithmetic done carefully in place. Learned on dish tags, a restaurant's opening days and a payment log that doesn't balance."
sources:
  - { title: "Henry S. Warren, Hacker's Delight, 2nd ed. (Addison-Wesley, 2012), chapter 2: basics" }
  - { title: "Python docs, int.bit_count and bitwise operations", url: "https://docs.python.org/3/library/stdtypes.html#int.bit_count" }
  - { title: "LeetCode 136, Single Number", url: "https://leetcode.com/problems/single-number/" }
  - { title: "Thali, its dishes and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-22
---

## Before you start

You need integers, loops and `functools.reduce` (or a plain loop). Nothing else this week builds on it, and interviews mostly use these tricks as warm-ups or as one step inside a bigger problem. About 40 minutes with the exercises.

## The situation: filtering 50,000 dishes by tags

Each Thali dish carries tags: veg, Jain (no onion or garlic), spicy, contains nuts, gluten-free, bestseller. A customer filters "veg and Jain, no nuts", and the app must check every dish in the city on every filter change.

:::think
Before reading on: if each dish stores its tags as a Python set of strings, what does one check cost? There are only six possible tags. What is the smallest thing that could hold "which of six tags does this dish have"?
:::

## The obvious fix, and why it hurts

```python
def matches_slow(tags: set[str], want: set[str], ban: set[str]) -> bool:
    return want <= tags and not (ban & tags)

assert matches_slow({"veg", "jain", "gluten-free"}, {"veg", "jain"}, {"nuts"})
assert not matches_slow({"veg", "nuts"}, {"veg"}, {"nuts"})
```

It is correct and clear. But every dish carries a set object with string hashes, and every check builds and compares sets: tens of bytes per tag, and real work per check. When there are only a handful of yes/no facts, there is a far smaller and faster form.

## The idea: one bit per tag

An integer is stored as **bits**, ones and zeros: 13 is `0b1101` (8 + 4 + 1). Give each tag one bit position and a dish's tags fit in one small integer, a **bitmask**. Then set operations become single CPU instructions:

| want | operator | example |
| --- | --- | --- |
| both | `&` (AND) | `0b1100 & 0b1010 == 0b1000` |
| either | `\|` (OR) | `0b1100 \| 0b1010 == 0b1110` |
| exactly one | `^` (XOR) | `0b1100 ^ 0b1010 == 0b0110` |
| shift | `<<`, `>>` | `1 << 3 == 0b1000` |

An analogy: a row of six light switches on a wall. The whole state of the room is one glance at the row, not a list of notes.

```python
VEG, JAIN, SPICY, NUTS, GLUTEN_FREE, BESTSELLER = (1 << i for i in range(6))

def matches(tags: int, want: int, ban: int) -> bool:
    return (tags & want) == want and (tags & ban) == 0

paneer = VEG | JAIN | GLUTEN_FREE
assert matches(paneer, VEG | JAIN, NUTS)
assert not matches(VEG | NUTS, VEG, NUTS)
assert paneer == 0b010011
assert paneer & SPICY == 0                    # test one bit
assert (paneer | SPICY) & SPICY               # set it
assert (paneer & ~VEG) & VEG == 0             # clear it
```

In Python, `&` binds tighter than `==`, so `tags & want == want` means `(tags & want) == want`. In C and Java it is the other way round, and the same line is a classic bug. Brackets make it right in every language and obvious to the reader:

```python
assert (0b011 & 0b001 == 0b001) == ((0b011 & 0b001) == 0b001)   # Python: & first, then ==
assert not matches(paneer, VEG | SPICY, 0)
```

### Counting the ones

A restaurant's opening days are 7 bits, Monday first. How many days is it open? Python has `int.bit_count()`; the interview version uses one trick: `n & (n - 1)` **clears the lowest set bit**, because subtracting 1 flips that bit and every zero below it.

```python
def days_open(week: int) -> int:
    count = 0
    while week:
        week &= week - 1                      # drop the lowest 1
        count += 1
    return count

closed_tuesday = 0b1111101                    # bit 1 (Tuesday) is off
assert days_open(closed_tuesday) == 6 == closed_tuesday.bit_count()
assert 12 & 11 == 8                           # 1100 & 1011 = 1000
assert 12 & -12 == 4                          # n & -n keeps only the lowest 1
```

The loop runs once per **one**, not once per bit. Its cousin `n & -n` keeps only the lowest set bit; you will need it in the exercise.

## The change request: the payment log that doesn't balance

Every Thali order should appear **twice** in the payment log: once when the customer is charged and once when the restaurant is settled. At the end of the night, exactly one order appears only once: a stuck payment. The log has 2 million IDs. Find the stuck one, and the ops team asks for O(1) extra memory because the job runs on a tiny worker.

A dict of counts works but holds a million entries. XOR does it in one pass and one integer:

- `x ^ x == 0`: a value XORed with itself cancels;
- `x ^ 0 == x`;
- order doesn't matter.

So XOR every ID together: each pair cancels, and the single one is what is left.

```python
from functools import reduce
from operator import xor

def stuck_payment(log: list[int]) -> int:
    return reduce(xor, log, 0)

assert stuck_payment([4101, 4102, 4101, 4103, 4102]) == 4103
assert stuck_payment([7]) == 7
```

The same trick finds the **missing** ticket when tickets 0 to n should all be present and one is gone: XOR all of 0..n with all the tickets you have; everything present cancels.

```python
def missing_ticket(tickets: list[int]) -> int:
    return reduce(xor, range(len(tickets) + 1), 0) ^ reduce(xor, tickets, 0)

assert missing_ticket([3, 0, 1]) == 2
assert missing_ticket([0, 1, 2, 4, 5, 3, 7]) == 6
```

## A second change request: compound growth, fast

Finance wants to project Thali's order growth: 1.8% a week for n weeks, so 1.018 to the power n. Multiplying n times is O(n). **Fast power** halves the exponent instead: x¹⁰ = (x²)⁵, and x⁵ = x · (x²)². Read the exponent's bits from the bottom; each round squares x, and a 1 bit multiplies it into the result. O(log n) multiplications.

```python
def power(x: float, n: int) -> float:
    if n < 0:
        x, n = 1 / x, -n
    result = 1.0
    while n:
        if n & 1:                             # this bit of n is on
            result *= x
        x *= x                                # x, x², x⁴, x⁸, ...
        n >>= 1
    return result

assert power(2.0, 10) == 1024.0
assert abs(power(1.018, 52) - 1.018 ** 52) < 1e-9
assert power(2.0, -2) == 0.25
```

The same loop with integers and `% m` after each step is modular exponentiation, the core of RSA and of many "answer modulo 10⁹ + 7" questions. Python's built-in `pow(x, n, m)` does it too.

:::qa
? Do I need bits at SDE-2 interviews?
Rarely as the main question. They show up as warm-ups (Single Number, Counting Bits) and as one step inside bigger problems (bitmask states in DP, flags in system design). Know the five facts in the toolbox and move on.
? Why do negative numbers look strange?
Python integers have no fixed width, so `-1` behaves as an endless row of ones. For questions that say "32-bit", mask with `& 0xFFFFFFFF`; the Interview notes show how to convert back to a signed number.
? Is XOR's trick safe if a value can appear three times?
No. XOR cancels pairs only. "Every value appears three times except one" needs counting each bit position modulo 3.
? What about matrix questions (rotate, spiral)?
They are index arithmetic, not a pattern: draw a 3 × 3 and a 1 × 4 case, write the bounds, and check both. The Interview notes have rotate, spiral and set-zeroes.
:::

## When not to use it

- Many possible flags (hundreds of tags), or the readers of your code are not used to bit tricks: a set is clearer; clarity wins outside hot paths.
- Values can appear an odd number of times other than once: XOR no longer isolates the answer; use a dict of counts.
- Floating-point power where precision matters: use `math.pow` or `**`, and say that fast power is about the number of multiplications.

## Try it

:::exercise Bits by hand
Work these out without running code: (a) `0b1011 & 0b0110`; (b) `22 & 21`, and what it tells you about 22; (c) the XOR of [9, 4, 9, 7, 4]; (d) how many multiplications fast power needs for x¹⁶.
--- answer
(a) `0b0010`, which is 2. (b) 22 is `10110`, 21 is `10101`; the AND is `10100` = 20: 22 with its lowest set bit cleared. (c) 9 and 4 cancel in pairs, so 7. (d) 16 is `10000`: four squarings (x², x⁴, x⁸, x¹⁶) plus one multiply into the result, so 5. A plain loop needs 15.
:::

:::exercise Two stuck payments
Finish `two_stuck(log)`: every order ID in `log` appears exactly twice, except **two** different IDs that each appear once. Return those two, smaller first. Try to use O(1) extra memory: one XOR pass, then split.
--- starter python
```python
def two_stuck(log: list[int]) -> list[int]:
    ...   # your code
```
--- examples
```python
def test_two_singles():
    """4102 and 4105 each appear once"""
    assert two_stuck([4101, 4102, 4101, 4103, 4105, 4103]) == [4102, 4105]
```
--- tests
```python
def test_only_the_two():
    """Nothing else in the log"""
    assert two_stuck([9, 3]) == [3, 9]

def test_zero_is_an_id():
    """0 is a valid order id"""
    assert two_stuck([0, 5, 5, 1]) == [0, 1]

def test_neighbours_in_value():
    """The two differ in only the lowest bit"""
    assert two_stuck([10, 11, 2, 2]) == [10, 11]

def test_big_log():
    """200,001 pairs and two singles"""
    log = list(range(1, 200_002)) * 2 + [500_000, 777_777]
    assert two_stuck(log) == [500_000, 777_777]
```
--- hint
XOR the whole log. Pairs cancel, so you get a ^ b for the two singles. Since a ≠ b, at least one bit of a ^ b is 1, and on that bit a and b differ.
--- hint
Take `low = x & -x` (the lowest such bit). XOR together only the IDs that have that bit set: the pairs still cancel, and what is left is one of the two singles. The other is `x ^ that`.
--- answer
```python
def two_stuck(log: list[int]) -> list[int]:
    both = 0
    for order in log:
        both ^= order
    low = both & -both
    one = 0
    for order in log:
        if order & low:
            one ^= order
    other = both ^ one
    return sorted([one, other])
```
:::

## Your toolbox

Added in this lesson:

- A handful of yes/no flags: one integer, one bit per flag; test with `&`, set with `|`, clear with `& ~`.
- Bracket bit operations, `(a & b) == c`: Python reads it right either way, C and Java don't.
- `n & (n - 1)` drops the lowest 1; `n & -n` keeps only it; `int.bit_count()` counts the ones.
- Pairs cancel under XOR: the single value, or the missing number, in one pass and O(1) memory.
- Fast power: square and halve, O(log n); `pow(x, n, m)` for modular powers.
- Matrices: draw the small cases and check the bounds (see the Interview notes).

## Interview notes

### What to say out loud

1. "Every value appears twice except one, in O(1) memory: XOR everything; pairs cancel."
2. "`n & (n - 1)` clears the lowest set bit, so counting bits takes as many steps as there are ones; `n & -n` keeps only the lowest set bit."
3. "Python ints have no fixed width; for a 32-bit question I mask with `& 0xFFFFFFFF` and convert back to signed."
4. For powers: "square and halve the exponent: O(log n) multiplications."
5. For matrices: "no clever algorithm, just careful indexes; I'll check a single row and a single column."

### When to reach for it

- "Every element appears twice except one", "find the missing number", "O(1) extra space": XOR.
- Count, reverse or test bits of a number.
- Powers and big exponents: fast exponentiation.
- Rotate, spiral or zero a matrix in place: careful index arithmetic, no clever algorithm.

These are rarely the main question at SDE-2 level, but they show up as warm-ups and as one step inside bigger problems. Learn the five facts below and move on.

### Five facts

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

### Adding without +: 32-bit masks in Python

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

### Fast power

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

### Matrices in place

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

### Bugs that cost people the round

- Python's unbounded ints in 32-bit questions: masks are needed, and `~` gives a negative number.
- Spiral matrix on a single row or column: walking back over the same cells. The `top < bottom` and `left < right` checks stop it.
- Set Matrix Zeroes: overwriting the marker row before reading it.

### Order to solve this week

Single Number, Number of 1 Bits, Counting Bits, Reverse Bits. Stretch: Missing Number, Sum of Two Integers, Pow(x, n), Rotate Image, Spiral Matrix, Set Matrix Zeroes.
