A printer in the kitchen has lost all its spaces. The slip says `chaidosachai`.

Write `read_slip(text, menu)`. It returns **every** way to cut the text into dishes from the menu, each as a list. `menu` is a list of names. A dish can come more than once.

- `read_slip("chaidosa", ["chai", "dosa"])` returns `[["chai", "dosa"]]`.
- If there's no way, it returns an empty list.
- The order of the ways doesn't matter.
