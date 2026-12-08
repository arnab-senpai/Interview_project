---
id: dsa-trie
title: "Tries (prefix trees)"
track: dsa
kind: primer
patternId: trie
minutes: 30
summary: "Many lookups by prefix over a set of words: a tree where each edge is one character. Insert and search cost O(length of the word), whatever the number of words."
sources:
  - { title: "LeetCode 208, Implement Trie (Prefix Tree)", url: "https://leetcode.com/problems/implement-trie-prefix-tree/" }
  - { title: "LeetCode 212, Word Search II", url: "https://leetcode.com/problems/word-search-ii/" }
  - { title: "Robert Sedgewick and Kevin Wayne, Algorithms, 4th ed., section 5.2: Tries", url: "https://algs4.cs.princeton.edu/52trie/" }
lastVerified: 2026-12-08
---

## When to reach for it

- "Starts with", autocomplete, "replace each word with its shortest root": prefix questions.
- Searching for many words at once in one grid or text (Word Search II): one trie walk replaces one search per word.
- Wildcards like `b.d` where `.` matches any letter.

A hash set answers "is this exact word present" just as fast. The trie wins only when prefixes matter. Say that.

## The structure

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

## Wildcards: branch on "."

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

## Shortest root: stop at the first end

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

## Traced example: Word Search II (trie plus backtracking)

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

## Complexity to say out loud

- Insert, search, starts_with: O(L) for a word of length L.
- Space: O(total characters of all words) in the worst case, less when prefixes are shared.
- Word Search II: O(rows * cols * 3^L) in the worst case, but the trie prunes most paths early.

## Bugs that cost people the round

- `search` returning true for a prefix because it forgot to check `end`.
- In Word Search II, adding the same word twice when two paths spell it (pop the word once found).
- Using a list of 26 children and then indexing with `ord(ch) - ord("a")` on input with capitals. A dict avoids it.

## Order to solve this week

Implement Trie, Design Add and Search Words, Replace Words, Word Search II.
