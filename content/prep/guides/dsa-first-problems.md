---
id: dsa-first-problems
title: "Your first three problems, solved together"
track: dsa
kind: primer
format: lesson
minutes: 45
summary: "Three easy problems, solved slowly from the question to the tested code, so you know what to do with an empty editor. Each one ends with a small variation for you."
sources:
  - { title: "Python tutorial, More control flow tools: for, range and functions", url: "https://docs.python.org/3/tutorial/controlflow.html" }
  - { title: "Python tutorial, Data structures: lists and dictionaries", url: "https://docs.python.org/3/tutorial/datastructures.html" }
  - { title: "The cricket club and its scores are made up for this lesson" }
lastVerified: 2026-12-22
---

## Before you start

You need Python's `for`, `if`, lists and dictionaries, and O(n) from the Big-O lesson. You do not need to have solved an interview problem before.

Most people who get stuck do not lack a clever idea. They do not know what to do in the **first five minutes**. So we solve three problems together, in the same six steps each time.

## The six steps

1. **Say it back.** What goes in, what comes out? Use your own words.
2. **Do a small example by hand.** On paper, with real numbers.
3. **Watch your hand.** What did you do, and what did you have to remember on the way?
4. **Write that as a plan,** in plain words.
5. **Turn the plan into code,** line by line.
6. **Walk through the code** with your example, and then with an awkward one: empty, a single item, all the same.

Step 3 is the secret. **What you remember while you do it by hand becomes your variables.**

## Problem 1: the best score

A cricket club has the scores of one season. Return the highest score, and the match in which it was made. Matches count from 0. If two matches tie, take the earlier one.

`scores = [31, 78, 12, 78]` gives `(78, 1)`.

**Say it back.** A list of numbers goes in. A pair comes out: the highest number, and its position. On a tie, the first position.

**By hand.** Put a finger on 31. "Best so far is 31, in match 0." Next, 78. "Better. Best is 78, in match 1." Then 12. "No." Then 78. "Not better, only equal. Keep match 1."

:::think
What did you have to remember while your finger moved? Write down the names that you would give these things.
:::

**Watch your hand.** Two things: the best score so far, and its match. So we need two variables.

**The plan.** Start with the first match as the best. Go through the others. If a score is higher than the best, remember it and its match. At the end, give back both.

```python
def best_score(scores: list[int]) -> tuple[int, int]:
    best = scores[0]
    best_match = 0
    for match in range(1, len(scores)):
        if scores[match] > best:         # higher, not equal: the earlier match wins a tie
            best = scores[match]
            best_match = match
    return best, best_match

assert best_score([31, 78, 12, 78]) == (78, 1)
```

**Walk through it.**

| match | score | higher than best? | best after | best_match after |
| --- | --- | --- | --- | --- |
| start | | | 31 | 0 |
| 1 | 78 | yes | 78 | 1 |
| 2 | 12 | no | 78 | 1 |
| 3 | 78 | no, equal | 78 | 1 |

**The awkward cases.** One match: the loop does not run, and the answer is that match. Good. An empty list: `scores[0]` fails. So you ask the interviewer, "Can the list be empty?" Asking is part of the solution.

**The cost.** One walk through the list: O(n) time. Two variables: O(1) space.

**What to take with you:** the best so far. You carry a champion along, and replace it when a better one comes.

:::exercise The longest run of wins
`results` is a text such as `"WWLWWWL"`, with W for a win and L for a loss. Write `longest_wins(results)`, which returns the length of the longest run of wins in a row. For this example it is 3.

Do it by hand first. What do you have to remember? It is two things again.
--- starter python
```python
def longest_wins(results: str) -> int:
    ...   # your code
```
--- examples
```python
def test_the_example():
    """WWLWWWL has a run of two and a run of three"""
    assert longest_wins("WWLWWWL") == 3
```
--- tests
```python
def test_no_matches():
    """An empty season"""
    assert longest_wins("") == 0

def test_only_losses():
    """LLL has no win"""
    assert longest_wins("LLL") == 0

def test_run_at_the_end():
    """The longest run is the last thing in the text"""
    assert longest_wins("WLWW") == 2

def test_all_wins():
    """A perfect season"""
    assert longest_wins("WWWWW") == 5
```
--- hint
Remember the length of the run you are in now, and the longest run so far.
--- hint
On a W, the current run grows by one, and you compare it with the longest. On an L, the current run goes back to 0.
--- answer
```python
def longest_wins(results: str) -> int:
    longest = 0
    current = 0
    for r in results:
        if r == "W":
            current += 1
            longest = max(longest, current)
        else:
            current = 0
    return longest
```
Updating `longest` inside the W branch matters. If you update it only when an L comes, a run at the very end is never counted.
:::

## Problem 2: player of the season

After each match somebody is named player of the match. Return the player who was named most often. If two are level, return the one who was named first.

`names = ["Isha", "Dev", "Isha", "Kabir", "Dev"]` gives `"Isha"`.

**Say it back.** A list of names goes in, one name comes out. Isha and Dev both have two, and Isha was named first.

**By hand.** Most people make a tally: a name, and a stroke for each time it comes up.

```text
Isha   ||
Dev    ||
Kabir  |
```

:::think
You need something that gives you the number of strokes for a name, quickly. Which Python type goes from a name to a number?
:::

**Watch your hand.** You remembered a count **for each name**. A dictionary does that: the name is the key, and the count is the value.

**The plan.** Go through the names and count each one. Then go through the counts and keep the best so far, as in problem 1.

```python
def player_of_the_season(names: list[str]) -> str:
    wins: dict[str, int] = {}
    for name in names:
        wins[name] = wins.get(name, 0) + 1    # 0 when we meet the name for the first time

    best = names[0]
    for name in wins:
        if wins[name] > wins[best]:
            best = name
    return best

assert player_of_the_season(["Isha", "Dev", "Isha", "Kabir", "Dev"]) == "Isha"
```

**Walk through it.** After the first loop, `wins` is `{"Isha": 2, "Dev": 2, "Kabir": 1}`. A Python dictionary keeps the order in which the keys arrived. So Isha comes first, Dev is only equal, and Isha stays.

**The slow way, and why it is slow.** You could call `names.count(name)` for each name. It is short, but `count` walks through the whole list each time. That is a hidden loop, so O(n²).

**The cost.** One loop over the names and one over the counts: O(n) time. The dictionary may hold every name: O(n) space. You bought speed with memory.

**What to take with you:** the tally. When the question says "how often", "most", "duplicate" or "the same letters", think of a dictionary.

:::exercise The first new name
Write `first_single(names)`, which returns the first player who was named exactly **once**, or `None` when there is no such player. For `["Isha", "Dev", "Isha", "Kabir"]` it is `"Dev"`.
--- starter python
```python
def first_single(names: list[str]) -> str | None:
    ...   # your code
```
--- examples
```python
def test_the_example():
    """Isha was named twice, Dev and Kabir once, and Dev came first"""
    assert first_single(["Isha", "Dev", "Isha", "Kabir"]) == "Dev"
```
--- tests
```python
def test_everybody_twice():
    """Nobody was named exactly once"""
    assert first_single(["Isha", "Dev", "Dev", "Isha"]) is None

def test_no_names():
    """No matches yet"""
    assert first_single([]) is None

def test_the_last_name():
    """Only the last one is single"""
    assert first_single(["Isha", "Isha", "Isha", "Dev"]) == "Dev"

def test_a_long_history():
    """100,000 names, each twice, and one single name at the end"""
    names = [str(i) for i in range(50_000)] * 2 + ["Kabir"]
    assert first_single(names) == "Kabir"
```
--- hint
You cannot know that a name is single until you have seen the whole list. So count first, and decide afterwards.
--- hint
Make the tally in one loop. Then go through `names` again, in order, and return the first one whose count is 1.
--- answer
```python
def first_single(names: list[str]) -> str | None:
    seen: dict[str, int] = {}
    for name in names:
        seen[name] = seen.get(name, 0) + 1
    for name in names:
        if seen[name] == 1:
            return name
    return None
```
Two loops, one after the other: O(n).
:::

## Problem 3: the same from both ends

The club wants a shirt number that reads the same from both sides, such as 1221. Given the number as text, say whether it does.

`"1221"` gives `True`. `"1231"` gives `False`.

**Say it back.** A text goes in. `True` or `False` comes out.

**By hand.** You put one finger on the first digit and one on the last. Equal? Move both one step towards the middle. Equal again? Go on until the fingers meet.

:::think
What do your two fingers become in the code? And when exactly do you stop? Try it with four digits, and then with five.
:::

**Watch your hand.** You remembered two **positions**. With five digits, both fingers end on the middle one, and there is nothing left to compare. So you go on only while the left finger is really left of the right one.

```python
def same_from_both_ends(text: str) -> bool:
    left = 0
    right = len(text) - 1                # the last position, not the length
    while left < right:
        if text[left] != text[right]:
            return False                 # one difference is enough
        left += 1
        right -= 1
    return True

assert same_from_both_ends("1221")
assert not same_from_both_ends("1231")
assert same_from_both_ends("12321")
```

**Walk through `"1231"`.**

| left | right | digits | what happens |
| --- | --- | --- | --- |
| 0 | 3 | 1 and 1 | equal, move on |
| 1 | 2 | 2 and 3 | different, return False |

**The awkward cases.** One digit: `left` and `right` are both 0, the loop does not start, and the answer is `True`. An empty text: `right` is -1, and again it is `True`.

**The cost.** Each step uses up two digits, so there are n / 2 steps. That is O(n) time, and O(1) space.

**What to take with you:** two fingers. In the next lessons they are called two pointers.

:::exercise Turn the queue around
Write `turn_around(queue)`, which reverses the list **in place**: change the list that you get, do not make a second one, and return nothing. `["a", "b", "c"]` becomes `["c", "b", "a"]`. Do not use `reverse()` or slicing.
--- starter python
```python
def turn_around(queue: list) -> None:
    ...   # your code
```
--- examples
```python
def test_three_people():
    """a, b, c becomes c, b, a"""
    queue = ["a", "b", "c"]
    turn_around(queue)
    assert queue == ["c", "b", "a"]
```
--- tests
```python
def test_four_people():
    """An even number has no middle person"""
    queue = [1, 2, 3, 4]
    turn_around(queue)
    assert queue == [4, 3, 2, 1]

def test_empty_and_single():
    """Nothing to swap"""
    empty, one = [], [7]
    turn_around(empty)
    turn_around(one)
    assert empty == [] and one == [7]

def test_returns_nothing():
    """It changes the list and returns None"""
    assert turn_around([1, 2]) is None
```
--- hint
Two fingers again. What do you do with the two people that the fingers point at?
--- hint
Swap them: `queue[left], queue[right] = queue[right], queue[left]`. Then move both fingers.
--- answer
```python
def turn_around(queue: list) -> None:
    left, right = 0, len(queue) - 1
    while left < right:
        queue[left], queue[right] = queue[right], queue[left]
        left += 1
        right -= 1
```
:::

## What to do when you are stuck

You will be, and so is everybody else. This order helps:

1. Take a smaller example. Three items instead of six.
2. Do it by hand again, slowly, and say what you remember.
3. Write the slow version that works. Two loops are fine. A slow answer that is right can be improved, and an empty editor cannot.
4. Look for the inner loop. What is it searching for? Could you have remembered it?
5. After 15 minutes, read the idea, not the code. Close it, and write the code yourself. Tomorrow, write it again from memory.

:::qa
? How long should an easy problem take?
Today, as long as it takes. After a few weeks, aim for 15 minutes with the talking included.
? Should I learn solutions by heart?
Learn the idea and what it remembers: the best so far, the tally, the two fingers. The code follows from that. Code learned by heart breaks with the first small change in the question.
? Is it all right to use max() or reversed()?
In real code, always. In an interview, say that you know it, and ask whether they want to see the loop.
? I understood it, but I cannot write it alone.
That is normal, and it is the reason the app brings each problem back after a day, three days and a week. Reading is not the same skill as writing.
:::

## Your toolbox

Added in this lesson:

- Six steps: say it back, small example, watch your hand, plan, code, walk through.
- What you remember by hand becomes your variables.
- **The best so far:** one walk, one champion.
- **The tally:** a dictionary from a thing to its count.
- **Two fingers:** one position from each end, until they meet.
- Awkward inputs: empty, one item, all the same, the answer at the very end.

## Interview notes

- **First sentence:** "Let me say it back to check that I understood." Then give a small example with its answer.
- **Ask early:** Can it be empty? Can there be ties? Is it sorted? May I change the input?
- **Talk while you plan,** and get a nod before you code: "I will go through once and keep the best so far. Does that sound right?"
- **Test aloud** with your example, then with one awkward input. Do it before they ask.
- **End with the cost:** "O(n) time, O(1) extra space."
- **Three ideas from this lesson** that come back everywhere: best so far, tally, two fingers.
