---
id: lld-snake-ladder
title: "LLD problem: snake and ladder"
track: lld
kind: problem
format: lesson
minutes: 60
summary: "A small game that tests clean modelling, grown from a one-function version that can't be tested: a Dice behind an interface so every rule has an exact test, snakes and ladders as one jump map, house rules as settings, and events for whoever is watching instead of prints."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and Observer" }
  - { title: "Python docs, random.Random (seeded, reproducible)", url: "https://docs.python.org/3/library/random.html#random.Random" }
  - { title: "Python docs, collections.deque (rotating turn order)", url: "https://docs.python.org/3/library/collections.html#collections.deque" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design snake and ladder: a 100-square board with snakes (go down) and ladders (go up), two or more players taking turns, a dice roll each turn, first to reach 100 wins."

Everyone knows the game, so the round is not about rules. It tests three habits: modelling only what matters, making randomness testable, and absorbing rule changes without `if`s everywhere. It is often a 45-minute round. Try it with the template first.

## Step 1: requirements, as a conversation

- **You:** Board size always 100?
- **Interviewer:** Make it configurable; 100 by default.
- **You:** Can a square be the start of one jump and the end of another? Can a jump start at 100?
- **Interviewer:** No to both. Reject such boards.
- **You:** Must a player land exactly on 100? If they're on 98 and roll a 5?
- **Interviewer:** House rules vary. Exact landing by default; make it a setting.
- **You:** Does a six give another roll? Three sixes in a row?
- **Interviewer:** Off by default. If on, three sixes lose the turn.
- **You:** Should the game print moves, or does a UI show them?
- **Interviewer:** A UI later. For now, the game must be testable.
- **You:** Saving, networked play?
- **Interviewer:** Out of scope.

Agreed, written at the top of the file:

- Board of N squares (default 100) with jumps; invalid boards rejected.
- Two or more players, in turn order, starting off the board at 0.
- Settings: exact finish (on), extra turn on a six (off), three sixes lose the turn.
- The game reports moves, jumps and the winner to whoever is watching. It is fully testable.

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| board, snake, ladder | class `Board` (size, one dict of jumps) | snakes and ladders behave the same: move from a to b |
| player | class `Player` (name, position) | changes as the game goes |
| dice | interface `Dice`; `RandomDice(seed)`, `FixedDice([...])` | the one source of chance, swappable |
| house rules | value object `Rules` | settings that vary |
| game | class `Game` (`play_turn`, `play`) | turn order and the rules of a move |
| "whoever is watching" | interface `GameListener`; `Recorder` for tests | Observer: the game never prints |
| turn, square | not classes | a method call and an integer |

## Version 1: one function

```python
import random

def play_v1(players: list[str], snakes: dict[int, int], ladders: dict[int, int]) -> str:
    pos = {p: 0 for p in players}
    while True:
        for p in players:
            new = pos[p] + random.randint(1, 6)
            if new > 100:
                continue
            if new in snakes:
                new = snakes[new]
            elif new in ladders:
                new = ladders[new]
            pos[p] = new
            if new == 100:
                return p

winner = play_v1(["asha", "ben"], snakes={62: 19, 98: 78}, ladders={4: 14, 28: 84})
assert winner in ("asha", "ben")                     # the only thing we can check
```

It plays a correct game. Now look at the last line: it is the only test you can write. Is the ladder at 4 used correctly? Does a snake work? You can't tell, because every run rolls different numbers.

## Change request 1: "prove the ladder works"

:::think
To test "a player on 0 who rolls 4 climbs to 14", you need the dice to roll a 4 on demand. Without editing the game for each test, how could a test choose what the dice rolls?
:::

**Put the dice behind an interface and pass it into the game.** The real game gets a `RandomDice`; a test gets a `FixedDice([4, 1, 6])` that rolls exactly those numbers in order. The game only calls `dice.roll()` and can't tell the difference. That one move makes every rule testable, and it is the thing most candidates miss.

A real-world picture: a flight simulator. Pilots practise engine failures on demand, because the simulator lets the instructor choose what goes wrong and when. The cockpit is the same; only the source of events is swapped.

A seed gives the other half: `RandomDice(seed=7)` rolls the same "random" sequence every time, so a whole game can be replayed.

## Change request 2: "our family plays with different rules"

Exact finish, extra turn on a six, three sixes lose the turn. Version 1 hard-codes one set of rules in the loop. The fix is a small `Rules` object of settings passed to the game, read in exactly the places each rule applies. If rules later grow into many variants ("landing on someone sends them home"), each becomes a Strategy; with three yes/no rules, settings are enough. Say that trade-off.

## Change request 3: "snakes and ladders are the same thing"

Version 1 has two dictionaries and an `if`/`elif`. But a snake and a ladder do the same thing: land on a, end on b. One dictionary of **jumps** removes a branch and a class of bugs. The difference matters only for **checking** the board (no jump starts at the end, no jump lands on another jump's start), and `Board` does that once when it is built.

## Change request 4: "the UI needs to show each move"

Version 1 would grow `print` calls. Then the console, a web UI and a test all fight over output. Instead, the game announces events ("moved", "jumped", "stayed", "won") to a list of listeners: week 3's Observer. A test listener just records them, and the test checks the record.

## Step 6: reference code

```python
from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass, field
from typing import Protocol

class Dice(Protocol):
    def roll(self) -> int: ...

class RandomDice:
    def __init__(self, seed: int | None = None, faces: int = 6) -> None:
        self._rng, self._faces = random.Random(seed), faces

    def roll(self) -> int:
        return self._rng.randint(1, self._faces)

class FixedDice:
    def __init__(self, rolls: list[int]) -> None:
        self._rolls = deque(rolls)

    def roll(self) -> int:
        return self._rolls.popleft()

@dataclass(frozen=True)
class Board:
    size: int
    jumps: dict[int, int]

    def __post_init__(self) -> None:
        for start, end in self.jumps.items():
            if not (1 <= start < self.size and 1 <= end <= self.size and start != end):
                raise ValueError(f"bad jump {start} -> {end}")
            if end in self.jumps:
                raise ValueError(f"jump {start} -> {end} lands on another jump's start")

    def resolve(self, square: int) -> int:
        return self.jumps.get(square, square)

@dataclass(frozen=True)
class Rules:
    exact_finish: bool = True
    extra_turn_on_six: bool = False
    max_sixes_in_a_row: int = 3

@dataclass
class Player:
    name: str
    position: int = 0

class GameListener(Protocol):
    def on_event(self, kind: str, player: str, detail: tuple) -> None: ...

class Recorder:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, tuple]] = []

    def on_event(self, kind: str, player: str, detail: tuple) -> None:
        self.events.append((kind, player, detail))

@dataclass
class Game:
    board: Board
    players: list[Player]
    dice: Dice
    rules: Rules = field(default_factory=Rules)
    listeners: list[GameListener] = field(default_factory=list)
    winner: Player | None = None

    def __post_init__(self) -> None:
        if len(self.players) < 2:
            raise ValueError("at least two players")
        self._order = deque(self.players)

    def _emit(self, kind: str, player: Player, *detail: int) -> None:
        for listener in self.listeners:
            listener.on_event(kind, player.name, detail)

    def _move(self, p: Player, roll: int) -> None:
        target = p.position + roll
        if target > self.board.size:
            if self.rules.exact_finish:
                self._emit("stayed", p, p.position, roll)
                return
            target = self.board.size
        self._emit("moved", p, p.position, target)
        landed = self.board.resolve(target)
        if landed != target:
            self._emit("jumped", p, target, landed)
        p.position = landed

    def play_turn(self) -> None:
        if self.winner:
            raise RuntimeError("game over")
        p = self._order[0]
        sixes = 0
        while True:
            roll = self.dice.roll()
            sixes += roll == 6
            if self.rules.extra_turn_on_six and sixes == self.rules.max_sixes_in_a_row:
                self._emit("turn_lost", p, sixes)       # three sixes: turn ends, no move
                break
            self._move(p, roll)
            if p.position == self.board.size:
                self.winner = p
                self._emit("won", p, p.position)
                return
            if not (self.rules.extra_turn_on_six and roll == 6):
                break
        self._order.rotate(-1)                          # next player

    def play(self, max_turns: int = 10_000) -> Player:
        for _ in range(max_turns):
            self.play_turn()
            if self.winner:
                return self.winner
        raise RuntimeError("no winner")
```

## Step 6b: tests that prove the rules

```python
board = Board(10, {3: 8, 9: 2})                 # ladder 3 -> 8, snake 9 -> 2

# Ladder up, snake down, and the events say so.
rec = Recorder()
a, b = Player("asha"), Player("ben")
g = Game(board, [a, b], FixedDice([3, 1, 1]), listeners=[rec])
g.play_turn(); g.play_turn(); g.play_turn()
assert a.position == 2 and b.position == 1      # asha: 0 -> 3 -> 8, then 8 -> 9 -> 2
assert ("jumped", "asha", (3, 8)) in rec.events and ("jumped", "asha", (9, 2)) in rec.events

# Exact finish: overshooting 10 from 8 with a 4 means staying put; a 2 then wins.
a, b = Player("asha", 8), Player("ben")
g = Game(board, [a, b], FixedDice([4, 1, 2]))
g.play_turn(); g.play_turn(); g.play_turn()
assert g.winner is a and a.position == 10

# Without exact finish, the overshoot wins at once.
a, b = Player("asha", 8), Player("ben")
g = Game(board, [a, b], FixedDice([4]), Rules(exact_finish=False))
g.play_turn()
assert g.winner is a

# A six gives another roll; three sixes lose the turn.
a, b = Player("asha"), Player("ben")
g = Game(Board(30, {}), [a, b], FixedDice([6, 2, 6, 6, 6, 1]), Rules(extra_turn_on_six=True))
g.play_turn()
assert a.position == 8                          # 6 then 2
g.play_turn()
assert b.position == 12                         # 6 and 6 moved, the third 6 ended the turn
g.play_turn()
assert a.position == 9

# A seeded game is reproducible, and bad boards are rejected.
def replay(seed: int) -> tuple[str, int]:
    players = [Player("asha"), Player("ben"), Player("chen")]
    board = Board(100, {4: 14, 9: 31, 28: 84, 62: 19, 87: 24, 98: 78})
    w = Game(board, players, RandomDice(seed)).play()
    return w.name, sum(p.position for p in players)
assert replay(7) == replay(7)
for bad in ({5: 5}, {5: 101}, {5: 9, 9: 20}):
    try:
        Board(100, bad)
        raise AssertionError("should reject")
    except ValueError:
        pass
```


## Mistakes reviewers see

- **`random.randint` inside the game.** Nothing can be tested exactly. Inject the dice.
- **A `Snake` class and a `Ladder` class with the same code.** One jump map; the names matter only for display.
- **`print` inside the game.** Use listeners; the core stays testable and the UI is swappable.
- **Rules as scattered `if`s,** so each house rule edits several methods. Settings in one `Rules` object, read in one place each.
- **No board validation.** A jump that starts at 100, or chains of jumps, give endless or strange games.
- **Classes for `Square`, `Turn`, `Cell`** that hold nothing. Model what has behaviour.

:::qa
? Is `FixedDice` "test code inside production code"?
It's a second implementation of an interface, and it's useful outside tests too: replaying a saved game is `FixedDice(saved_rolls)`. Either way, the game depends on the `Dice` interface, not on either class.
? Why a `deque` for turn order?
`rotate(-1)` moves the current player to the back in O(1), and the player at index 0 is always the one whose turn it is. A list with an index that wraps around also works; say which and why.
? What does `frozen=True` on `Board` buy?
The board can't change after it is checked, so the checks stay true for the whole game. Rules are frozen for the same reason.
? Should `Player` know about the board?
No. A player is a name and a position. Moving is the game's job, because it needs the board, the rules and the other players.
? How would this become a multiplayer server?
Each `Game` is independent state. Keep games in a dictionary by id, with one lock per game for moves arriving from network threads, and store the seed and rolls so any game can be replayed.
:::

:::exercise Count snake bites
The family wants to know who got bitten most. Write `BiteCounter`, a listener that counts, per player, the jumps that went **down**. Plug it into a game without editing `Game`.

```python
class BiteCounter:
    def __init__(self) -> None:
        ...   # your code
    def on_event(self, kind: str, player: str, detail: tuple) -> None:
        ...
```
--- hint
A "jumped" event's detail is `(from_square, to_square)`. A bite is when `to_square < from_square`.
--- answer
```python
class BiteCounter:
    def __init__(self) -> None:
        self.bites: dict[str, int] = {}

    def on_event(self, kind: str, player: str, detail: tuple) -> None:
        if kind == "jumped" and detail[1] < detail[0]:
            self.bites[player] = self.bites.get(player, 0) + 1

bites = BiteCounter()
a, b = Player("asha"), Player("ben")
g = Game(Board(10, {3: 8, 9: 2}), [a, b], FixedDice([3, 1, 1]), listeners=[bites])
for _ in range(3):
    g.play_turn()
assert bites.bites == {"asha": 1}                    # the ladder at 3 is not a bite; the snake at 9 is
```
:::

:::exercise A new house rule: bumping
Some families play that landing on a square where another player stands sends that player back to 0. Write `BumpGame`, a subclass of `Game` that adds the rule, and emit a "bumped" event. Don't edit `Game`.
--- hint
Override `_move`: call the parent's `_move`, then look at the other players' positions. Players at 0 are off the board and can't be bumped.
--- answer
```python
class BumpGame(Game):
    def _move(self, p: Player, roll: int) -> None:
        super()._move(p, roll)
        for other in self.players:
            if other is not p and other.position == p.position and p.position != 0:
                other.position = 0
                self._emit("bumped", other, p.position)

rec2 = Recorder()
a, b = Player("asha"), Player("ben", 5)
bump = BumpGame(Board(20, {}), [a, b], FixedDice([5]), listeners=[rec2])
bump.play_turn()
assert a.position == 5 and b.position == 0 and ("bumped", "ben", (5,)) in rec2.events
```

Subclassing worked because `Game` has a clear `_move` step to extend. If house rules multiply, the better design turns each into a small rule object that the game runs after every move.
:::

## Interview notes

**Requirements:** configurable board with validated jumps; two or more players in turn order; settings for exact finish, extra turn on six, three sixes lose the turn; events for a UI; fully testable.

**Classes:** `Board` (one jump map, validated, frozen); `Player`; `Dice` interface with `RandomDice(seed)` and `FixedDice`; `Rules` settings; `Game` (deque turn order, `play_turn`, `play`); `GameListener` (Observer).

**Say out loud:** injectable dice is the key testability move (and gives replay); snakes and ladders share one mechanism; rules as settings until they grow, then Strategy; the game never prints.

**Extensions to rehearse:**

- **More rule variants:** "a snake bite sends you to the start", "landing on another player sends them home". Each is a hook in `_move`; if they pile up, turn `Rules` into a list of Strategy objects applied after each move.
- **Special squares:** a square that gives an extra turn or skips the next one. Generalise jumps into `Square` effects (a jump is one effect type).
- **Many games at once (a server):** each `Game` is independent state; keep them in a dict by game id, one lock per game if moves arrive from network threads.
- **Saving and replaying:** store the seed and the list of rolls; replaying them through `FixedDice` rebuilds the game exactly. That is why the dice is injectable.
- **Board generation:** random boards must be fair: no loops of jumps, no jump at 100, a reachable finish. Validate with a BFS over squares (week 7) before starting.
