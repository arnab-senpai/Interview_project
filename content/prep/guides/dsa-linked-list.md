---
id: dsa-linked-list
title: "Linked lists"
track: dsa
kind: primer
patternId: linked-list
minutes: 35
summary: "Pointer surgery with three tools: a dummy head so the first node is not special, slow and fast pointers to find the middle or a loop, and reversal in place."
sources:
  - { title: "Robert W. Floyd, cycle detection (the tortoise and the hare), as described in Knuth, The Art of Computer Programming, Vol. 2, 3.1 exercise 6" }
  - { title: "LeetCode, ListNode definition used by its Python linked-list problems", url: "https://leetcode.com/problems/reverse-linked-list/" }
lastVerified: 2026-12-08
---

## When to reach for it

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

## Tool 1: the dummy head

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

## Tool 2: reverse in place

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

## Tool 3: slow and fast pointers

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

## Traced example: Reorder List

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

## Complexity to say out loud

O(n) time for every tool here, O(1) extra memory. Converting to a Python list and back is O(n) memory: fine as a first answer if you say so, but the interviewer will usually ask for the in-place version.

## Bugs that cost people the round

- Losing the rest of the list: overwriting `node.next` before saving it.
- Forgetting to cut the first half (`slow.next = None`), which leaves a loop.
- `fast.next.next` without checking `fast.next` first.
- Comparing values (`slow.val == fast.val`) to detect a loop. Two nodes can hold the same value; compare with `is`.
- n-th from the end: move the lead pointer n steps first, from a dummy head, so removing the real head works.

## Order to solve this week

Reverse Linked List, Merge Two Sorted Lists, Linked List Cycle, Reorder List, Remove Nth Node From End of List. Stretch: Copy List with Random Pointer, Add Two Numbers, LRU Cache (also week 4's LLD problem), Merge k Sorted Lists (heap, week 5).
