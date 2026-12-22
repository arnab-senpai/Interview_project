A lake has a few rowing boats. People rent one, and if none is there, they can wait, but not too many of them.

Write one class, `BoatHouse(boats, max_waiting, notify)`. `boats` is a list of names.

- `rent(person)`: returns the name of a free boat. If there's none, the person waits, and it returns `None`. If `max_waiting` people are waiting already, it's a `ValueError`
- `give_back(boat)`: if somebody is waiting, the boat goes to **the first of them** at once, and `notify(person, boat)` tells them. If nobody is, the boat is free again. If a boat isn't out at the moment, it's a `ValueError`

Many people use it at the same time. So:

- Your class has a `self.lock`, made with `Lock()`. Whoever looks and then changes something holds it.
- `notify` sends a message over the network. It's slow, so it's called while the lock is **open**.
