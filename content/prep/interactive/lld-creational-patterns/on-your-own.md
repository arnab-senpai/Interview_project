A small game needs levels with enemies.

Write two classes:

- `EnemyFactory`:
  - `register(kind, cls)` adds a kind of enemy
  - `make(kind)` returns a **new** enemy of that kind. An unknown kind is a `ValueError`
- `LevelBuilder(factory)`, with steps that can be chained:
  - `name(text)`
  - `add(kind, count)` adds that many enemies
  - `build()` returns a `Level` with `name` and `enemies`. A level without a name or without enemies is a `ValueError`

`Level(name, enemies)` is there already. You can go on using a builder after `build()`, and that must **not** change a level that is already finished.
