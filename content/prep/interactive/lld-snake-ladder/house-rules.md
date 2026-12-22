"Maybe later" has come. At the Raos' house, a six means: roll again. And if somebody rolls three sixes in a row, that's too much luck, and they have to go back.

At the Khans' house, neither of the two counts. Both families want to use your game.

## The idea: the slip of paper in the box

In many game boxes, there's a slip of paper: "This is how **we** play." Before the game, everybody has a look at it, and the game is the same all the same.

`Rules` is this slip of paper. It has two lines:

| Line | Means |
| --- | --- |
| `six_again` | after a six, you roll again |
| `most_sixes` | that many sixes in one turn are too many; 0 means that there's no limit |

`turn()` in the editor is the one from the last step, a bit shorter. Until now, a turn was one roll. Now it can be several.

```task
six-again
```

```task
three-sixes
```
