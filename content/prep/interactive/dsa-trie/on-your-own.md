In the call centre, people want to type as little as possible. For each customer name, find the **shortest beginning that no other name has**.

Write `short_codes(names)`. It returns a list with one text for each name, in the same order.

- `short_codes(["asha", "arun", "ravi"])` returns `["as", "ar", "r"]`.
- If a name is the beginning of another one, there's no such text. Then use the whole name: `["ann", "anna"]` gives `["ann", "anna"]`.

No name is there twice. There can be 5,000 names, and some of them are long.
