A dice game for the train. You collect points as long as you dare, but a one ruins everything.

**A turn:** you roll again and again. Each roll from 2 to 6 is added to the points of **this turn**. With a **1**, the points of this turn are lost, and it's the next player's turn. After each good roll, you decide: go on, or stop and put the points in the bank. In the bank, they're safe.

Whoever has `goal` points or more, bank and turn together, wins at once, without being asked.

Write one class, `Greed(players, roll, goal)`.

- `players` is a dictionary from a name to a function `goes_on(turn, bank)`. It gets the points of this turn and the player's own points in the bank, and returns `True` for "go on". The order in the dictionary is the order of play
- `roll()` returns the next number
- `bank`: a dictionary from each name to their safe points
- `winner`: a name, or `None`
- `watchers`: a list of functions. After each turn, each is called once with `(name, points, bank)`. `points` is what this turn has brought, so 0 after a one, and `bank` is what the player has now
- `turn()`: plays one whole turn. If the game is over, it's a `ValueError`
- `play()`: plays until somebody wins, and returns the name
