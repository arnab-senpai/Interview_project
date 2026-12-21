---
id: dsa-trie
title: "Tries, on Thali's search bar"
track: dsa
kind: primer
format: lesson
patternId: trie
minutes: 45
summary: "Many lookups by prefix over a set of words: a tree where each edge is one character, so insert and search cost O(length of the word) however many words there are. Learned on Thali's dish search box, its suggestions and smudged order slips."
sources:
  - { title: "LeetCode 208, Implement Trie (Prefix Tree)", url: "https://leetcode.com/problems/implement-trie-prefix-tree/" }
  - { title: "LeetCode 212, Word Search II", url: "https://leetcode.com/problems/word-search-ii/" }
  - { title: "LeetCode 1268, Search Suggestions System", url: "https://leetcode.com/problems/search-suggestions-system/" }
  - { title: "Robert Sedgewick and Kevin Wayne, Algorithms, 4th ed., section 5.2: Tries", url: "https://algs4.cs.princeton.edu/52trie/" }
  - { title: "Thali, its dishes and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need dicts, classes with `__init__`, and the recursion lesson from week 3. The backtracking lesson from earlier this week helps for the grid search in the Interview notes. About 45 minutes with the exercises.

## The situation: the search box

Thali's search box in Mumbai covers about 50,000 dish names across restaurants. As the customer types "bir", "biry", "birya", the box should show dishes that start with what they have typed, after **every keystroke**.

:::think
Before reading on: the simplest way is to check every dish name with `startswith` on every keystroke. How much work is that for 50,000 names and a 10-letter search? Now notice that "biryani", "biryani rice" and "bisi bele bath" all begin with "bi". What could you store once, so that the shared start is only looked at once?
:::

## The obvious fix, and why it hurts

```python
def starting_with_slow(dishes: list[str], typed: str) -> list[str]:
    return [d for d in dishes if d.startswith(typed)]

menu = ["biryani", "bisi bele bath", "biryani rice", "bhel puri", "dosa"]
assert starting_with_slow(menu, "bir") == ["biryani", "biryani rice"]
```

Each keystroke scans every name: 50,000 checks, ten times for a 10-letter search, for every customer typing at dinner. The work grows with the number of dishes, even though the answer depends only on the few that share the prefix.

## The idea: one shared path per prefix

A **trie** (prefix tree, from re*trie*val) stores words letter by letter. Each node is a dict from a character to the next node, plus a flag that says "a word ends here". Words that share a start share the same path, so "biryani" and "biryani rice" share b, i, r, y, a, n, i.

An analogy: a library's card catalogue drawers labelled B, then Bi, then Bir. To find everything starting with "bir" you open three drawers; you don't read every card in the building.

```python
class Node:
    __slots__ = ("kids", "end")

    def __init__(self) -> None:
        self.kids: dict[str, "Node"] = {}
        self.end = False

class Trie:
    def __init__(self) -> None:
        self.root = Node()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            node = node.kids.setdefault(ch, Node())   # make the child if it is missing
        node.end = True

    def walk(self, s: str) -> "Node | None":
        node = self.root
        for ch in s:
            node = node.kids.get(ch)
            if node is None:
                return None
        return node

    def search(self, word: str) -> bool:
        node = self.walk(word)
        return node is not None and node.end           # "biry" is a prefix, not a dish

    def starts_with(self, prefix: str) -> bool:
        return self.walk(prefix) is not None

t = Trie()
for d in menu:
    t.insert(d)
assert t.search("biryani") and not t.search("biry")
assert t.starts_with("biry") and not t.starts_with("pav")
```

Inserting or looking up a word of length L takes L steps, whether the trie holds 5 dishes or 50,000.

### What the tree looks like

After inserting "bhel puri", "biryani" and "bisi bele bath", the root has one child, b. Under b there are h and i. Under i there are r and s. Each word's last letter has `end = True`. "biryani rice" continues from the node for "biryani", whose `end` is already True: a node can both end a word and have children.

## The change request: show the first three suggestions

The search box shows up to three dishes under the box, in alphabetical order. Walk down to the prefix's node, then walk its subtree, visiting children in alphabetical order, and stop after three words.

```python
def suggest(trie: Trie, prefix: str, limit: int = 3) -> list[str]:
    start = trie.walk(prefix)
    out: list[str] = []
    if start is None:
        return out

    def go(node: Node, word: str) -> None:
        if len(out) == limit:
            return
        if node.end:
            out.append(word)
        for ch in sorted(node.kids):                    # alphabetical order
            go(node.kids[ch], word + ch)
            if len(out) == limit:
                return

    go(start, prefix)
    return out

t2 = Trie()
for d in ["biryani", "bisi bele bath", "biryani rice", "bhel puri", "bhindi masala", "dosa"]:
    t2.insert(d)
assert suggest(t2, "b") == ["bhel puri", "bhindi masala", "biryani"]
assert suggest(t2, "biry") == ["biryani", "biryani rice"]
assert suggest(t2, "x") == []
```

The work is the prefix length plus the part of the subtree you visit before finding three, not the whole menu. (The space character in "bhel puri" is just another key in the dict.)

## A second change request: smudged order slips

Some restaurant tablets scan paper order slips. A smudged letter comes through as `.`, as in "d.sa" or "pan.er". The kitchen screen should say whether the slip matches a dish on the menu.

At a `.`, any child could be the right letter, so try each child: a small depth-first search that only branches at the dots.

```python
def matches(trie: Trie, pattern: str) -> bool:
    def go(node: Node, i: int) -> bool:
        if i == len(pattern):
            return node.end
        ch = pattern[i]
        if ch == ".":
            return any(go(kid, i + 1) for kid in node.kids.values())
        kid = node.kids.get(ch)
        return kid is not None and go(kid, i + 1)

    return go(trie.root, 0)

t3 = Trie()
for d in ["dosa", "paneer", "pav bhaji"]:
    t3.insert(d)
assert matches(t3, "d.sa") and matches(t3, "pan..r") and matches(t3, "....")
assert not matches(t3, "do.") and not matches(t3, "p.v")
```

`"do."` fails because it would need a three-letter dish; `"...."` matches "dosa". Without a trie, you would compare the pattern against every dish of the right length; with it, every letter that isn't a dot cuts the search down to one branch.

:::qa
? Why not a set of all dish names?
A set answers "is this exact dish on the menu" in O(L) too. It can't answer "which dishes start with bir" without scanning every name. Use a set for exact lookups and a trie when prefixes matter.
? Why not a sorted list and binary search?
That is a good answer too: `bisect_left(sorted_names, prefix)` finds the first name with that prefix, and the matches follow it. It uses less memory than a trie. A trie is better when you add words often, need wildcards, or walk many prefixes at once, as in Word Search II.
? Dict of children or a list of 26?
A list of 26 is faster in C or Java with lowercase input only. In Python a dict is simpler and handles spaces, digits and capitals.
? Does deleting a word need to remove nodes?
Setting `end = False` is enough for correctness. Removing empty nodes saves memory; say that you would do it if many words are deleted.
:::

## When not to use it

- Only exact lookups: a set or dict.
- Fuzzy search with typos anywhere (not just a known smudged position): edit distance or a proper search engine, not a plain trie.
- Memory is tight and the words share few prefixes: every character becomes a node with its own dict; a sorted list with `bisect` is far smaller.

## Try it

:::exercise Trie or not?
For each, say trie, set, or sorted list with bisect, and why: (a) check whether a coupon code is valid; (b) suggest restaurant names as the customer types; (c) block any phone number that starts with one of 2,000 known spam prefixes.
--- answer
(a) A set: it is an exact lookup. (b) A trie (or a sorted list with bisect, if the names rarely change): it is a prefix question asked on every keystroke. (c) A trie of the spam prefixes: walk the phone number down it and stop at the first node with `end`; that is "shortest root", the same as Replace Words in the Interview notes.
:::

:::exercise Suggestions on every keystroke
Finish `keystroke_suggestions(dishes, typed)`: after each character of `typed`, list up to three dish names that start with what has been typed so far, in alphabetical order. Return one list per keystroke. Dish names may repeat in the input; show each name once.
--- starter python
```python
def keystroke_suggestions(dishes: list[str], typed: str) -> list[list[str]]:
    ...   # your code
```
--- examples
```python
def test_typing_biry():
    """Four keystrokes, fewer matches each time"""
    menu = ["biryani", "bisi bele bath", "biryani rice", "bhel puri", "bhindi masala", "dosa"]
    assert keystroke_suggestions(menu, "biry") == [
        ["bhel puri", "bhindi masala", "biryani"],
        ["biryani", "biryani rice", "bisi bele bath"],
        ["biryani", "biryani rice"],
        ["biryani", "biryani rice"],
    ]
```
--- tests
```python
def test_no_match_after_a_point():
    """Once nothing matches, later keystrokes show nothing either"""
    assert keystroke_suggestions(["dosa", "dal"], "dx") == [["dal", "dosa"], []]

def test_repeated_names_once():
    """The same dish listed by three restaurants appears once"""
    assert keystroke_suggestions(["idli", "idli", "idli", "idiyappam"], "id") == [["idiyappam", "idli"], ["idiyappam", "idli"]]

def test_exact_name_and_longer():
    """A dish that is a prefix of another comes first"""
    assert keystroke_suggestions(["pav", "pav bhaji", "pakora"], "pav") == [
        ["pakora", "pav", "pav bhaji"], ["pakora", "pav", "pav bhaji"], ["pav", "pav bhaji"]]

def test_empty_typed():
    """Nothing typed, nothing to show"""
    assert keystroke_suggestions(["dosa"], "") == []

def test_big_menu():
    """20,000 dishes: a prefix past the last dish shows nothing"""
    menu = [f"dish {i:05d}" for i in range(20_000)]
    out = keystroke_suggestions(menu, "dish 2")
    assert out[0] == ["dish 00000", "dish 00001", "dish 00002"]
    assert out[-1] == []
    assert keystroke_suggestions(menu, "dish 1")[-1] == ["dish 10000", "dish 10001", "dish 10002"]
```
--- hint
Build a trie once. Then walk it one character per keystroke, keeping the current node; don't restart from the root each time. If the node becomes `None`, every later keystroke gets `[]`.
--- hint
For each node you reach, collect up to three words below it by visiting children in sorted order and stopping early, like `suggest` in this lesson. Inserting a repeated name just sets `end` again, so repeats show once for free.
--- answer
```python
def keystroke_suggestions(dishes: list[str], typed: str) -> list[list[str]]:
    root: dict = {}
    for d in dishes:
        node = root
        for ch in d:
            node = node.setdefault(ch, {})
        node["$"] = True

    def first_three(node: dict, word: str, out: list[str]) -> None:
        if len(out) == 3:
            return
        if "$" in node:
            out.append(word)
        for ch in sorted(k for k in node if k != "$"):
            first_three(node[ch], word + ch, out)
            if len(out) == 3:
                return

    result, node, prefix = [], root, ""
    for ch in typed:
        prefix += ch
        node = node.get(ch) if node is not None else None
        out: list[str] = []
        if node is not None:
            first_three(node, prefix, out)
        result.append(out)
    return result
```
:::

## Your toolbox

Added in this lesson:

- Prefix questions over many words: a trie, a dict of children plus an `end` flag per node.
- Insert, search, starts_with: O(L) each; `search` checks `end`, `starts_with` doesn't.
- Suggestions: walk to the prefix, then visit children in sorted order and stop at the limit.
- Wildcards: branch over every child only at the `.`.
- Many words in one grid: one trie, one backtracking walk, prune when the path isn't a prefix.
- Exact lookups only: a set. Prefixes, rarely changing: a sorted list and `bisect` also works.

## Interview notes

### What to say out loud

1. "The questions are about prefixes, so a trie: each node is a dict of next characters plus a flag for 'a word ends here'."
2. "Insert and lookup are O(L) for a word of length L, independent of how many words are stored."
3. "A hash set would do exact lookups just as well; the trie earns its place because of prefixes" (or wildcards, or many words searched at once).
4. "`search` checks the end flag; `starts_with` doesn't." Say it before the interviewer catches it.
5. For many words in one grid: "One trie of all the words, one backtracking walk, and I stop as soon as the path is not a prefix."

### When to reach for it

- "Starts with", autocomplete, "replace each word with its shortest root": prefix questions.
- Searching for many words at once in one grid or text (Word Search II): one trie walk replaces one search per word.
- Wildcards like `b.d` where `.` matches any letter.

A hash set answers "is this exact word present" just as fast. The trie wins only when prefixes matter. Say that.

### The structure

Each node is a dict from character to child node, plus a flag saying "a word ends here". The root is empty. "app" and "apple" share the path a, p, p; the node after the second p has `end = True` and still has a child l.

```python
class TrieNode:
    __slots__ = ("children", "end")

    def __init__(self) -> None:
        self.children: dict[str, "TrieNode"] = {}
        self.end = False

class Trie:
    def __init__(self) -> None:
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True

    def _walk(self, s: str) -> TrieNode | None:
        node = self.root
        for ch in s:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def search(self, word: str) -> bool:
        node = self._walk(word)
        return node is not None and node.end      # a prefix alone is not a word

    def starts_with(self, prefix: str) -> bool:
        return self._walk(prefix) is not None

t = Trie()
for w in ("apple", "app", "bat"):
    t.insert(w)
assert t.search("app") and t.search("apple") and not t.search("ap")
assert t.starts_with("ap") and not t.starts_with("c")
```

### Wildcards: branch on "."

Add and Search Words: a `.` matches any child, so the search becomes a small DFS over children at that position.

```python
class WordDictionary:
    def __init__(self) -> None:
        self.root = TrieNode()

    def add_word(self, word: str) -> None:
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True

    def search(self, word: str) -> bool:
        def go(node: TrieNode, i: int) -> bool:
            if i == len(word):
                return node.end
            if word[i] == ".":
                return any(go(child, i + 1) for child in node.children.values())
            child = node.children.get(word[i])
            return child is not None and go(child, i + 1)
        return go(self.root, 0)

wd = WordDictionary()
for w in ("bad", "dad", "mad"):
    wd.add_word(w)
assert not wd.search("pad") and wd.search("bad") and wd.search(".ad") and wd.search("b..")
```

### Shortest root: stop at the first end

Replace Words: walk each word down the trie and stop at the first node with `end = True`.

```python
def replace_words(roots: list[str], sentence: str) -> str:
    trie = Trie()
    for r in roots:
        trie.insert(r)

    def shortest_root(word: str) -> str:
        node = trie.root
        for i, ch in enumerate(word):
            node = node.children.get(ch)
            if node is None:
                return word
            if node.end:
                return word[: i + 1]
        return word

    return " ".join(shortest_root(w) for w in sentence.split())

assert replace_words(["cat", "bat", "rat"], "the cattle was rattled by the battery") == "the cat was rat by the bat"
```

### Traced example: Word Search II (trie plus backtracking)

Words ["oath", "pea", "eat", "rain"] in the grid below. Searching each word separately repeats work; instead put all words in a trie and run one backtracking walk from every cell, following the trie as you go. The moment a grid path is not a prefix in the trie, stop.

```
o a a n
e t a e
i h k r
i f l v
```

From (0, 0) 'o': the trie has 'o', go on. Neighbour (0, 1) 'a' is under 'o', go on. (1, 1) 't', then (2, 1) 'h': the node has `end`, so "oath" is found. From (1, 0) 'e': its neighbours are 'o', 'i' and 't', and the trie has no "eo", "ei" or "et", so that walk stops at once. From (1, 3) 'e': 'a' at (1, 2), then 't' at (1, 1): "eat" found. "pea" and "rain" never get past their first letters' neighbours. Store the whole word on its end node so you do not rebuild strings, and clear it once found so it is reported once.

```python
def find_words(board: list[list[str]], words: list[str]) -> list[str]:
    root: dict = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node["$"] = w                               # the word itself marks the end

    rows, cols, found = len(board), len(board[0]), []

    def go(r: int, c: int, parent: dict) -> None:
        ch = board[r][c]
        node = parent.get(ch)
        if node is None:
            return                                  # not a prefix of any word: prune
        if "$" in node:
            found.append(node.pop("$"))             # report once
        board[r][c] = "#"
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and board[nr][nc] != "#":
                go(nr, nc, node)
        board[r][c] = ch
        if not node:
            parent.pop(ch)                          # leaf used up: trim so later walks stop sooner

    for r in range(rows):
        for c in range(cols):
            go(r, c, root)
    return found

grid = [list("oaan"), list("etae"), list("ihkr"), list("iflv")]
assert sorted(find_words(grid, ["oath", "pea", "eat", "rain"])) == ["eat", "oath"]
```

### Complexity to say out loud

- Insert, search, starts_with: O(L) for a word of length L.
- Space: O(total characters of all words) in the worst case, less when prefixes are shared.
- Word Search II: O(rows * cols * 3^L) in the worst case, but the trie prunes most paths early.

### Bugs that cost people the round

- `search` returning true for a prefix because it forgot to check `end`.
- In Word Search II, adding the same word twice when two paths spell it (pop the word once found).
- Using a list of 26 children and then indexing with `ord(ch) - ord("a")` on input with capitals. A dict avoids it.

### Order to solve this week

Implement Trie, Design Add and Search Words, Replace Words, Word Search II.
