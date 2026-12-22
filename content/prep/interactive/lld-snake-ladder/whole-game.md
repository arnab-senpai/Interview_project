Now with several players and a real die. The first idea is `random.randint(1, 6)` in the middle of the game.

But try to test that. "Does the ladder at 4 work?" You'd have to play until a four happens to come. And if a test fails, it's fine again the next time, because the die rolls something else.

## The idea: bring your own die

The game doesn't have a die in its pocket. **Whoever starts the game brings one along.** At home it's a real one. In a test, it's a trick die that rolls exactly what's written on a piece of paper.

You know it from the logger, which was given its clock.

## Watch a picnic

```replay
weather
```

## Now the game

```task
turns
```

```task
watchers
```

```task
game-over
```
