---
id: lld-snake-ladder
title: "LLD problem: snake and ladder"
track: lld
kind: problem
minutes: 60
summary: "A small game that tests clean modelling: a board of jumps, players in turn order, a Dice behind an interface so tests are deterministic, rules that change (exact landing on 100, extra turn on a six), and events for whoever is watching."
sources:
  - { title: "Gamma, Helm, Johnson, Vlissides, Design Patterns (1994), Strategy and Observer" }
  - { title: "Python docs, random.Random (seeded, reproducible)", url: "https://docs.python.org/3/library/random.html#random.Random" }
  - { title: "Python docs, collections.deque (rotating turn order)", url: "https://docs.python.org/3/library/collections.html#collections.deque" }
lastVerified: 2026-12-08
---

## The problem

Design the game: a 100-square board with snakes (go down) and ladders (go up), two or more players taking turns, a dice roll each turn, first to reach 100 wins. It is often asked as a 45 to 60 minute LLD round where the point is clean classes, testability and handling rule changes. Try it for 45 minutes with the template, then compare.

## Step 1: requirements

- Board size 100 (configurable). Snakes and ladders are jumps from one square to another; no square is both a start and an end of different jumps, and no jump starts at 100.
- Players start at 0 (off the board) and move by the roll.
- Rules to confirm, because they vary: must you land exactly on 100 (a roll that overshoots means you stay)? Does a 6 give another turn? Three 6s in a row lose the turn? Make each a setting.
- The game reports who won and can replay a whole game from a seed.
- Out of scope, mentioned: a UI, networked play, saving a game.

## Steps 2 to 4: entities and relationships

- `Board`: size and a dict of jumps (start to end). Validates jumps when built.
- `Player`: name and position.
- `Dice` (interface) with `roll()`: `RandomDice(seed)` and `FixedDice([...])` for tests.
- `Rules`: exact-finish and extra-turn-on-six flags (a small value object, or Strategy objects if rules grow).
- `Game`: board, players in turn order, dice, rules, listeners; `play_turn()` and `play()`.
- `GameListener`: gets "moved", "jumped" and "won" events (Observer), for a UI or a log.

```
Game --> Board, Dice (Strategy), Rules, Player*, GameListener* (Observer)
Board --> jumps: square -> square
```

## Step 5: patterns and why

- **Dice behind an interface:** the only source of randomness is injectable, so tests are deterministic. This is the thing most candidates miss.
- **Jumps as one map:** snakes and ladders behave the same (move from a to b); keeping them in one dict removes two near-identical code paths. Validation tells them apart only to check the board.
- **Rules as settings:** the follow-up is always "now change the rule". Flags (or a Strategy each, if they grow) mean no `if` statements spread around `Game`.
- **Observer for events:** the game does not print; it tells listeners. A console view and a test recorder are both listeners.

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

## Step 7: extensions to rehearse

- **More rule variants:** "a snake bite sends you to the start", "landing on another player sends them home". Each is a hook in `_move`; if they pile up, turn `Rules` into a list of Strategy objects applied after each move.
- **Special squares:** a square that gives an extra turn or skips the next one. Generalise jumps into `Square` effects (a jump is one effect type).
- **Many games at once (a server):** each `Game` is independent state; keep them in a dict by game id, one lock per game if moves arrive from network threads.
- **Saving and replaying:** store the seed and the list of rolls; replaying them through `FixedDice` rebuilds the game exactly. That is why the dice is injectable.
- **Board generation:** random boards must be fair: no loops of jumps, no jump at 100, a reachable finish. Validate with a BFS over squares (week 7) before starting.

## Self-review against the template

- Rules confirmed and made settings, not hard-coded `if`s.
- Randomness is injectable; every test uses fixed rolls or a seed.
- Snakes and ladders share one mechanism; the board rejects invalid jumps.
- Turn order is a rotating deque; the extra-turn and three-sixes rules are tested.
- Events go to listeners, so the core never prints.
