---
id: dsa-linked-list
title: "Linked lists, on a Thali rider's route"
track: dsa
kind: primer
format: lesson
patternId: linked-list
minutes: 50
summary: "Pointer surgery with three tools: a dummy head so the first node is not special, reversal in place, and slow and fast pointers to find the middle or a loop. Learned on a rider's chain of stops: cancel a stop, reverse the route, split it in half, and catch a route that loops forever."
sources:
  - { title: "Robert W. Floyd, cycle detection (the tortoise and the hare), as described in Knuth, The Art of Computer Programming, Vol. 2, 3.1 exercise 6" }
  - { title: "LeetCode, ListNode definition used by its Python linked-list problems", url: "https://leetcode.com/problems/reverse-linked-list/" }
  - { title: "Thali, its riders and its routes are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need a small class and the idea that a variable can point to an object. The week 3 recursion page helps for one section but is not required. This lesson takes about 50 minutes with the exercises.

## The situation: a rider's chain of stops

A Thali rider in Bengaluru carries several orders at once. The app keeps the route as a chain: each stop knows only the stop after it. The routing service likes it this way, because inserting a new pickup after the current stop, or dropping a cancelled one, only touches two arrows; nothing has to shift along, as it would in a Python list.

```python
from typing import Optional

class Stop:
    def __init__(self, order: str, next: "Optional[Stop]" = None):
        self.order = order        # the order delivered at this stop
        self.next = next          # the stop after this one, or None at the end

def route(*orders: str) -> Optional[Stop]:
    head = None
    for o in reversed(orders):
        head = Stop(o, head)
    return head

def orders(head: Optional[Stop]) -> list[str]:
    out = []
    while head:
        out.append(head.order)
        head = head.next
    return out

r = route("A", "B", "C")
assert orders(r) == ["A", "B", "C"]
assert r.next.next.order == "C" and r.next.next.next is None
```

This is a **singly linked list**: nodes and arrows. LeetCode calls the node `ListNode` with fields `val` and `next`; `Stop` is the same thing with a Thali name.

Four jobs come up this week, and each needs one tool:

1. A customer cancels: remove their stop, which might be the first one.
2. The rider returns to the hub: reverse the route.
3. Two riders split the route: find the middle.
4. A bug made a route loop: detect it.

## Job 1: cancel a stop, and the first stop is not special

:::think
Before reading on: write `cancel(head, order)` that removes the stop with that order. Then try it on a route where the cancelled stop is the **first** one. What extra code did you need?
:::

### The obvious fix, and why it hurts

To remove a stop you need the stop **before** it, so you can point it past. The first stop has no stop before it, so the obvious code grows a special case:

```python
def cancel_with_special_case(head: Optional[Stop], order: str) -> Optional[Stop]:
    if head and head.order == order:          # special case: the first stop
        return head.next
    cur = head
    while cur and cur.next:
        if cur.next.order == order:
            cur.next = cur.next.next
            return head
        cur = cur.next
    return head

assert orders(cancel_with_special_case(route("A", "B", "C"), "A")) == ["B", "C"]
assert orders(cancel_with_special_case(route("A", "B", "C"), "B")) == ["A", "C"]
```

It works, but every special case is a place for a bug, and real questions stack them: remove all matching stops, remove the n-th from the end, remove duplicates. Each one needs its own "but what if it is the head?".

### The idea: a dummy head

Put a fake stop in front of the real first one. Now every real stop, including the first, has a stop before it. Do the work, then return `dummy.next`, which is the real head, whatever happened to it.

```python
def cancel(head: Optional[Stop], order: str) -> Optional[Stop]:
    dummy = Stop("dummy", head)
    prev = dummy
    while prev.next:
        if prev.next.order == order:
            prev.next = prev.next.next    # point past it; the stop is gone from the route
            break
        prev = prev.next
    return dummy.next

assert orders(cancel(route("A", "B", "C"), "A")) == ["B", "C"]
assert orders(cancel(route("A", "B", "C"), "C")) == ["A", "B"]
assert orders(cancel(route("A"), "A")) == []
assert orders(cancel(None, "A")) == []
```

An analogy: a queue at a counter with a "queue starts here" sign. Nobody needs to know whether they are first; everyone is behind someone, even if it is only the sign.

The signal for a dummy head: **the head might change**. Removing nodes, merging two lists, partitioning, adding two numbers digit by digit.

## Job 2: reverse the route for the trip back

Reversing means every arrow must point the other way. Walk the chain with three names: `prev` (the part already reversed), `cur` (the stop being turned around) and `nxt` (saved before you break the arrow, or the rest of the route is lost).

```python
def reverse(head: Optional[Stop]) -> Optional[Stop]:
    prev = None
    cur = head
    while cur:
        nxt = cur.next        # 1. save the rest of the route
        cur.next = prev       # 2. turn this arrow around
        prev = cur            # 3. the reversed part now starts here
        cur = nxt             # 4. move on
    return prev

assert orders(reverse(route("A", "B", "C", "D"))) == ["D", "C", "B", "A"]
assert orders(reverse(route("A"))) == ["A"]
assert reverse(None) is None
```

### Watch it run

Route A → B → C:

| step | prev | cur | arrows after the step |
| --- | --- | --- | --- |
| start | None | A | A→B→C |
| 1 | A | B | A→None, B→C |
| 2 | B | C | B→A→None, C |
| 3 | C | None | C→B→A→None |

When `cur` runs off the end, `prev` is the new head. Draw this once on paper with boxes and arrows; after that, every "reverse part of a list" question is this loop with a different start and stop.

:::qa
? Why save `nxt` first?
Step 2 overwrites `cur.next`. Without the saved name, the rest of the route has no variable pointing to it and is lost.
? Can I reverse recursively?
Yes, and the recursion page shows it. In an interview offer this loop: O(1) memory and no recursion limit. A route of 10,000 stops would crash the recursive one in Python.
? Isn't a Python list simpler?
For storing stops, often yes. Linked lists earn their place where you splice in the middle a lot, or inside other structures: the LRU cache next week is a dict plus a doubly linked list. In interviews they mostly test whether you can move pointers without losing nodes.
:::

## Job 3: split the route between two riders

Dinner rush: the hub wants the second half of a long route handed to another rider. You do not know the length, and walking once to count and again to find the middle is two passes.

**Slow and fast pointers** do it in one: slow moves one stop at a time, fast moves two. When fast reaches the end, slow has covered half the distance.

```python
def middle(head: Optional[Stop]) -> Optional[Stop]:
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
    return slow                      # for an even count: the second of the two middles

assert middle(route("A", "B", "C", "D", "E")).order == "C"
assert middle(route("A", "B", "C", "D")).order == "C"
assert middle(None) is None
```

Reorder List, this week's medium, is jobs 2 and 3 together: find the middle, reverse the second half, then weave the two halves.

## Job 4: the route that never ends

A bug in the routing service points the last stop back to an earlier one: A → B → C → D → back to B. A rider's app that walks the route to draw it on the map now loops forever, and the app freezes.

:::think
You may use O(1) extra memory: no set of visited stops. How could two walkers on the same route tell that it loops? (Think of two runners on a circular track.)
:::

Run slow and fast again. If the route has an end, fast reaches it. If it loops, fast enters the loop and laps slow; each step closes the gap between them by one stop, so they must land on the same stop. This is Floyd's "tortoise and hare".

```python
def has_loop(head: Optional[Stop]) -> bool:
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:             # same object, not just the same order id
            return True
    return False

looped = route("A", "B", "C", "D")
looped.next.next.next.next = looped.next      # D points back to B
assert has_loop(looped) is True
assert has_loop(route("A", "B", "C")) is False
assert has_loop(None) is False
```

A set of visited stops also works and is fine to mention first, but it costs O(n) memory. The two-pointer version is O(1), which is what the follow-up question asks for.

## When not to use them

- You need the k-th item often: a linked list must walk k steps; a Python list jumps there in O(1).
- You mostly append at the end and read in order: a Python list or `deque` is simpler and faster in practice.
- Interviews rarely ask you to choose a linked list; they hand you one. Then the job is to move pointers safely, not to argue for the structure.

## Try it

:::exercise Draw the reversal
Reverse A → B → C → D on paper. After the second step of the loop, what do `prev` and `cur` point to, and which arrows have already been turned?
--- answer
After step 2, `prev` is B and `cur` is C. Turned so far: A → None and B → A. C → D is untouched. The route is in two pieces: the reversed part B → A → None (held by `prev`) and the rest C → D (held by `cur`).
:::

:::exercise Cancel every stop for a customer
A customer cancels all their orders, and they may have several stops on the route, including the first and the last. Finish `cancel_all(head, order)`: remove every stop whose `order` equals the given one, and return the new head. Use the `Stop` class from the lesson. Aim for one pass and O(1) extra memory.
--- starter python
```python
def cancel_all(head, order):
    ...   # your code
```
--- examples
```python
def test_middle_stop():
    """A stop in the middle goes"""
    assert orders(cancel_all(route("A", "X", "B"), "X")) == ["A", "B"]

def test_first_stop():
    """The first stop can go too"""
    assert orders(cancel_all(route("X", "A"), "X")) == ["A"]
```
--- tests
```python
def test_every_stop_goes():
    """A route of only that customer's stops becomes empty"""
    assert cancel_all(route("X", "X", "X"), "X") is None

def test_neighbours_in_a_row():
    """Two cancelled stops next to each other are both removed"""
    assert orders(cancel_all(route("A", "X", "X", "B", "X"), "X")) == ["A", "B"]

def test_empty_route():
    """No route, nothing to do"""
    assert cancel_all(None, "X") is None

def test_nothing_to_cancel():
    """Other customers' stops are untouched, in order"""
    assert orders(cancel_all(route("A", "B", "C"), "X")) == ["A", "B", "C"]
```
--- hint
Start from a dummy stop in front of the head, and return `dummy.next`.
--- hint
When `prev.next` must go, point past it and **do not** move `prev`: the new `prev.next` might need to go too.
--- answer
```python
def cancel_all(head, order):
    dummy = Stop("dummy", head)
    prev = dummy
    while prev.next:
        if prev.next.order == order:
            prev.next = prev.next.next
        else:
            prev = prev.next
    return dummy.next
```
:::

## Your toolbox

Added in this lesson:

- Draw boxes and arrows before you code; change one arrow at a time and save `next` before you overwrite it.
- The head might change: start from a dummy node and return `dummy.next`.
- Reverse with `prev`, `cur`, `nxt`; when `cur` is None, `prev` is the new head.
- Slow and fast pointers: the middle in one pass, and a loop detected in O(1) memory.
- Test empty, one node, two nodes, and changes at the head and the tail.

## Interview notes

### What to say out loud

1. "I'll draw the nodes and arrows first, then change pointers one at a time, saving `next` before I overwrite it."
2. "The head might change (it might be removed, or the list reversed), so I'll start from a dummy node and return `dummy.next`."
3. For the middle or a loop: "Two pointers, slow moves one step and fast moves two. When fast reaches the end, slow is in the middle; if they ever meet, there is a cycle."
4. "Edge cases I'll test: empty list, one node, two nodes, and the change happening at the head or the tail."
5. "O(n) time, O(1) extra space: I only move pointers, I never copy the list."

### When to reach for it

- The input is a linked list. There is no index: you get to a node only by walking, so most answers are one or two passes with a few pointers.
- You must change links in place with O(1) extra memory (reverse, reorder, remove, merge).
- "Is there a loop?", "find the middle", "the nth from the end": two pointers moving at different speeds or with a gap.

LeetCode gives you this class. The helpers below turn Python lists into linked lists and back, so you can test your code locally.

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

@dataclass
class ListNode:
    val: int = 0
    next: Optional[ListNode] = None

def build(values: list[int]) -> Optional[ListNode]:
    dummy = ListNode()
    tail = dummy
    for v in values:
        tail.next = ListNode(v)
        tail = tail.next
    return dummy.next

def to_list(head: Optional[ListNode]) -> list[int]:
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out

assert to_list(build([1, 2, 3])) == [1, 2, 3] and build([]) is None
```

### Tool 1: the dummy head

Whenever the head itself might change (removing the first node, merging two lists), start from a fake node in front of it and return `dummy.next`. The first real node then needs no special case.

```python
def merge_two_lists(a: Optional[ListNode], b: Optional[ListNode]) -> Optional[ListNode]:
    dummy = tail = ListNode()
    while a and b:
        if a.val <= b.val:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a or b                  # one list is used up; attach the rest of the other
    return dummy.next

assert to_list(merge_two_lists(build([1, 2, 4]), build([1, 3, 4]))) == [1, 1, 2, 3, 4, 4]
assert to_list(merge_two_lists(None, build([0]))) == [0]
```

### Tool 2: reverse in place

Three pointers: what came before, the current node, and what comes next. Save `next` before you overwrite it.

```python
def reverse(head: Optional[ListNode]) -> Optional[ListNode]:
    prev = None
    while head:
        nxt = head.next      # 1. save the rest of the list
        head.next = prev     # 2. point this node backwards
        prev = head          # 3. step both pointers forward
        head = nxt
    return prev

assert to_list(reverse(build([1, 2, 3, 4, 5]))) == [5, 4, 3, 2, 1]
assert reverse(None) is None
```

| step | prev | head | list as links stand |
| --- | --- | --- | --- |
| start | None | 1 | 1 -> 2 -> 3 |
| 1 | 1 | 2 | None <- 1, 2 -> 3 |
| 2 | 2 | 3 | None <- 1 <- 2, 3 |
| 3 | 3 | None | None <- 1 <- 2 <- 3 |

### Tool 3: slow and fast pointers

Slow moves one step, fast moves two. When fast reaches the end, slow is in the middle. If there is a loop, fast laps slow and they meet inside it.

```python
def middle(head: Optional[ListNode]) -> Optional[ListNode]:
    slow = fast = head
    while fast and fast.next:
        slow, fast = slow.next, fast.next.next
    return slow                         # for an even length, the second of the two middles

def has_cycle(head: Optional[ListNode]) -> bool:
    slow = fast = head
    while fast and fast.next:
        slow, fast = slow.next, fast.next.next
        if slow is fast:                # compare nodes, not values
            return True
    return False

assert middle(build([1, 2, 3, 4, 5])).val == 3 and middle(build([1, 2, 3, 4])).val == 3
looped = build([3, 2, 0, -4])
looped.next.next.next.next = looped.next      # tail points back to the node with 2
assert has_cycle(looped) and not has_cycle(build([1, 2]))
```

### Traced example: Reorder List

Reorder 1, 2, 3, 4, 5 into 1, 5, 2, 4, 3 in place. It is all three tools: find the middle, reverse the second half, then weave the two halves together.

```python
def reorder(head: Optional[ListNode]) -> None:
    if not head:
        return
    slow = fast = head                  # 1. middle: slow stops at the end of the first half
    while fast.next and fast.next.next:
        slow, fast = slow.next, fast.next.next
    second = reverse(slow.next)         # 2. reverse the second half and cut it off
    slow.next = None
    first = head                        # 3. weave: one from each half
    while second:
        f_next, s_next = first.next, second.next
        first.next, second.next = second, f_next
        first, second = f_next, s_next

for values, want in (([1, 2, 3, 4, 5], [1, 5, 2, 4, 3]), ([1, 2, 3, 4], [1, 4, 2, 3]), ([1], [1])):
    h = build(values)
    reorder(h)
    assert to_list(h) == want
```

With [1, 2, 3, 4, 5]: the first half is 1, 2, 3 (slow stops on 3), the second half 4, 5 reversed is 5, 4, and weaving gives 1, 5, 2, 4, 3. The second half is never longer than the first, which is why the loop runs on `second`.

### Complexity to say out loud

O(n) time for every tool here, O(1) extra memory. Converting to a Python list and back is O(n) memory: fine as a first answer if you say so, but the interviewer will usually ask for the in-place version.

### Bugs that cost people the round

- Losing the rest of the list: overwriting `node.next` before saving it.
- Forgetting to cut the first half (`slow.next = None`), which leaves a loop.
- `fast.next.next` without checking `fast.next` first.
- Comparing values (`slow.val == fast.val`) to detect a loop. Two nodes can hold the same value; compare with `is`.
- n-th from the end: move the lead pointer n steps first, from a dummy head, so removing the real head works.

### Order to solve this week

Reverse Linked List, Merge Two Sorted Lists, Linked List Cycle, Reorder List, Remove Nth Node From End of List. Stretch: Copy List with Random Pointer, Add Two Numbers, LRU Cache (also week 4's LLD problem), Merge k Sorted Lists (heap, week 5).
