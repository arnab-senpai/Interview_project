Your class `Rollout` brings a change to the servers. `start` runs once, and `tick` runs every minute. Now it installs the change on all 40 servers in `start`.

## One room first

Next time, Hugo begins with a single door:

```scene
one-room
```

If the lock is bad, one guest has a bad evening, and 39 don't notice anything. If it's fine, he goes on, and he can be a bit faster each time, because each group has shown that it works.

These groups are called **waves**. The first, very small one has a name of its own: the **canary**. Miners used to take a canary with them, because the bird noticed bad air before they did.

In code, a wave is just the first few names of a list:

```python
rooms = [f"room {n}" for n in range(1, 9)]
waves = (1, 3, 8)
rooms[:waves[0]]         # gives ["room 1"]
rooms[:waves[1]]         # gives ["room 1", "room 2", "room 3"]
len(rooms[:waves[2]])    # gives 8
```

```task
a-few-first
```

## Then wait

If Hugo changes one lock at noon, and all others at five past twelve, he has learned nothing. No guest has used the first one yet. He has to **give it time** to go wrong.

```python
began, wait = 12, 4      # hours
14 - began >= wait       # gives False
16 - began >= wait       # gives True
```

In your class, `self.since` is the minute in which the current wave began, and `self.WAIT` is how long to wait. `install_wave` does the rest: it installs the change on `new_servers()`, and it notices when the last wave is done.

```task
next-wave
```
