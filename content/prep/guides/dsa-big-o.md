---
id: dsa-big-o
title: "Big-O: will it still be fast tomorrow?"
track: dsa
kind: primer
format: lesson
minutes: 40
summary: "What people mean by O(1), O(n), O(n²) and O(log n), how to read the cost off a piece of code, and how to say it in an interview. No earlier knowledge needed."
sources:
  - { title: "Python wiki, TimeComplexity: what list, dict and set operations cost", url: "https://wiki.python.org/moin/TimeComplexity" }
  - { title: "Python tutorial, More control flow tools: for, range and functions", url: "https://docs.python.org/3/tutorial/controlflow.html" }
  - { title: "The parcel office and its numbers are made up for this lesson" }
lastVerified: 2026-12-22
---

## Before you start

You need to be able to read a `for` loop and an `if` in Python. Nothing else. Read slowly, and stop at each "think" box.

After this lesson you can look at a short function and say how it behaves when the input gets big. Almost every coding interview asks for that.

## The situation: the parcel office

Meera works at a parcel office. A customer comes in with a number, 417, and Meera looks for the parcel on a long shelf. The parcels are in no order. So she starts at the left and reads every label until she finds it.

With 10 parcels this takes a moment. In the festival season there are 10,000.

:::think
Meera is lucky when 417 is the first parcel. When is she unlucky? How many labels does she read then, for 10 parcels and for 10,000?
:::

## Count steps, not seconds

You could time her with a watch. But a faster colleague gives another time, and so does another day. The watch measures the person.

Counting **labels read** measures the method. In the worst case, when the parcel is last or missing, it is one label for each parcel on the shelf:

| Parcels | Labels read, worst case |
| --- | --- |
| 10 | 10 |
| 1,000 | 1,000 |
| 10,000 | 10,000 |

Here is Meera in Python:

```python
def find_parcel(shelf: list[int], wanted: int) -> int:
    for place in range(len(shelf)):
        if shelf[place] == wanted:      # read one label
            return place
    return -1                           # not here

assert find_parcel([88, 12, 417, 30], 417) == 2
assert find_parcel([88, 12, 417, 30], 5) == -1
```

We write **n** for the size of the input, here the number of parcels. The work grows in step with n: twice the parcels, twice the labels. People write this as **O(n)** and say "oh of n", or "linear".

That is the whole idea of Big-O: **when the input gets bigger, how does the work grow?**

## Four shapes that cover most of what you will see

### O(1): the size does not matter

If the parcels lie in numbered slots, and the customer says "slot 7", Meera walks to slot 7. One step, with ten slots or a million.

```python
def parcel_in_slot(slots: list[int], number: int) -> int:
    return slots[number]                # straight to the place

assert parcel_in_slot([88, 12, 417, 30], 2) == 417
```

O(1) does not mean "one step" or "instant". It means that the number of steps **stays the same** when n grows. Five steps are O(1) too.

### O(n): once past everything

One loop over the input, with a small amount of work for each item. Finding the heaviest parcel is O(n), because you have to look at each one.

### O(n²): everything against everything

The manager asks whether two parcels carry the same number by mistake. Meera takes the first parcel and compares it with every other one. Then the second. Then the third.

```python
def has_double(shelf: list[int]) -> bool:
    for i in range(len(shelf)):
        for j in range(i + 1, len(shelf)):
            if shelf[i] == shelf[j]:
                return True
    return False

assert has_double([5, 9, 5])
assert not has_double([5, 9, 7])
```

A loop inside a loop, both over the same input. Look at what growth does here:

| Parcels | Comparisons, about |
| --- | --- |
| 10 | 45 |
| 1,000 | 500,000 |
| 10,000 | 50 million |

Ten times the parcels, a **hundred** times the work. This shape is fine for a small shelf and hopeless for a large one.

### O(log n): throw half away

Now suppose the shelf is **sorted** by number. Meera opens it in the middle and sees 500. She wants 417, so everything to the right is out. She goes to the middle of what is left, and again half of it is gone.

:::think
You have 1,000 parcels, and each look halves what is left: 1,000, 500, 250, and so on. How many looks until one parcel is left? Guess first, then count on your fingers.
:::

About 10. For 1,000,000 parcels it is about 20. The size grew a thousand times, and the work only doubled. "Log n" is the answer to "how often can I halve n until 1 is left?"

You will write this method yourself in the binary search lesson. For now, remember the picture: **halving is very cheap**.

### Side by side

| n | O(1) | O(log n) | O(n) | O(n²) |
| --- | --- | --- | --- | --- |
| 10 | 1 | 4 | 10 | 100 |
| 1,000 | 1 | 10 | 1,000 | 1,000,000 |
| 100,000 | 1 | 17 | 100,000 | 10,000,000,000 |

Python does very roughly ten million simple steps in a second. So the last number in this table is a quarter of an hour, and the one beside it is a blink.

There is one more that you will meet soon: sorting a list costs **O(n log n)**. That is a little more than O(n), and far below O(n²).

## How to read the cost off a piece of code

Three rules are enough to begin with.

**1. One after the other: add, and keep the biggest.**

```python
def heaviest_and_lightest(weights: list[int]) -> tuple[int, int]:
    heaviest = weights[0]
    for w in weights:                   # n steps
        if w > heaviest:
            heaviest = w
    lightest = weights[0]
    for w in weights:                   # n more steps
        if w < lightest:
            lightest = w
    return heaviest, lightest

assert heaviest_and_lightest([4, 9, 2]) == (9, 2)
```

That is n + n = 2n steps. We drop the 2 and say O(n). Big-O is about the shape of the growth, and twice a straight line is still a straight line.

**2. One inside the other: multiply.** A loop of n steps inside a loop of n steps is n × n, so O(n²).

**3. Look for hidden loops.** Some short pieces of Python walk through a whole list:

| You write | What Python does | Cost |
| --- | --- | --- |
| `x in some_list` | reads it from the left, like Meera | O(n) |
| `max(some_list)`, `sum(some_list)` | looks at every item | O(n) |
| `some_list[7]` | goes straight there | O(1) |
| `some_list.append(x)` | puts it at the end | O(1) |

:::think
What does this cost, for a list of n names? `for name in names: if name in guests: ...`, where `guests` is also a list of n names. It has only one visible loop.
:::

It is O(n²). The `in` hides the second loop. In the arrays and hashing lesson you will replace that list by a `set`, which answers `in` in O(1), and the whole thing becomes O(n). That one change is behind a surprising number of interview problems.

## Memory counts too

The same question works for memory: how much **extra** space do you need when n grows?

- `find_parcel` keeps one number, `place`. That is O(1) space.
- A method that first copies the shelf into a second list needs O(n) space.

Interviewers ask for both, so get used to answering "time and space" together. Often you can buy time with memory.

:::qa
? Best case, average or worst case?
Say the worst case unless somebody asks for another. "O(n), when the parcel is last or missing."
? Why may I drop the 2 in 2n?
Because the question is how the work grows. If n doubles, 2n doubles too, exactly like n. For the same reason n² + n becomes n²: with n = 10,000 the n is only a ten-thousandth of the total.
? Is O(n) always better than O(n²)?
For big inputs, yes. With ten items you will not notice a difference, and the simpler code wins.
? What if there are two inputs?
Give them two letters. Comparing every parcel with every customer is O(p × c).
? Do I need the mathematics?
Not for interviews. You need to count loops, spot the hidden ones, and know the table above.
:::

## Try it

:::exercise Name the cost
Give the time cost of each one, with n the length of the list.

1. Print the first and the last item.
2. Print each item, and then print each item again.
3. For each item, print all the items.
4. For each item, print the first ten items.
5. Start with n, and halve it until it is 1.
--- answer
1. O(1). Two steps, whatever the length.
2. O(n). It is n + n, and we drop the 2.
3. O(n²). A full loop inside a full loop.
4. O(n). The inner loop always has ten steps. It does not grow with n, so it counts as a constant.
5. O(log n). That is what the logarithm counts.
:::

:::exercise One loop is enough
This function finds the biggest gap in weight between any two parcels. It compares all pairs, so it is O(n²):

```python
def biggest_gap_slow(weights: list[int]) -> int:
    best = 0
    for a in weights:
        for b in weights:
            best = max(best, a - b)
    return best

assert biggest_gap_slow([4, 9, 2]) == 7
```

Write `biggest_gap(weights)` that gives the same answer in O(n). The list has at least one weight.
--- starter python
```python
def biggest_gap(weights: list[int]) -> int:
    ...   # your code
```
--- examples
```python
def test_three_parcels():
    """The heaviest weighs 9 and the lightest 2"""
    assert biggest_gap([4, 9, 2]) == 7
```
--- tests
```python
def test_one_parcel():
    """One parcel has no gap"""
    assert biggest_gap([5]) == 0

def test_all_the_same():
    """Equal weights"""
    assert biggest_gap([3, 3, 3]) == 0

def test_heaviest_first():
    """The order does not matter"""
    assert biggest_gap([10, 6, 1]) == 9

def test_a_big_shelf():
    """200,000 parcels: two loops, one inside the other, would take many minutes"""
    assert biggest_gap(list(range(200_000))) == 199_999
```
--- hint
Which two parcels make the biggest gap? You can find each of them without looking at pairs.
--- hint
It is the heaviest minus the lightest. Find both in one walk, or use `max` and `min`.
--- answer
```python
def biggest_gap(weights: list[int]) -> int:
    heaviest = lightest = weights[0]
    for w in weights:
        heaviest = max(heaviest, w)
        lightest = min(lightest, w)
    return heaviest - lightest
```
`max(weights) - min(weights)` is just as good. It walks through the list twice, and 2n is still O(n).
:::

## Your toolbox

Added in this lesson:

- **n** is the size of the input. Big-O says how the work grows with it.
- O(1) stays the same, O(log n) halves, O(n) walks once, O(n log n) sorts, O(n²) compares everything with everything.
- One after the other: add, keep the biggest. One inside the other: multiply.
- `x in some_list` is a hidden loop.
- Always say time and space.

## Interview notes

- **How to say it:** "This goes through the list once and does constant work for each item, so O(n) time. It keeps two numbers, so O(1) extra space."
- **Say what n is,** and use two letters when there are two inputs.
- **Worst case by default.** Name the case: "when it is last or missing".
- **Drop constants and smaller terms:** 2n + 5 is O(n), and n² + n is O(n²).
- **Hidden loops in Python:** `in` on a list, `max`, `sum`, slicing, `list.pop(0)`, `list.insert(0, x)`.
- **What fits in about a second in Python:** O(n²) up to a few thousand items, O(n log n) up to a few hundred thousand.
- **The most common follow-up:** "Can you do better?" Look for the inner loop, and ask what it is searching for. Remembering it usually removes the loop.
