A rider wants to take the hot meals first. The bag is packed so that the best order is: the first stop, then the last, then the second, then the last but one, and so on.

Write `weave(head)`. It changes the order of the chain and returns the first stop.

- `A → B → C → D` becomes `A → D → B → C`
- `A → B → C → D → E` becomes `A → E → B → D → C`
- An empty route stays empty: return `None`.
- Change only the arrows. Don't make new nodes, and don't put the stops into a Python list.

`Node(val, next)` is ready, as before.
