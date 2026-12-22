The kitchen already has its busy blocks. They're sorted, and none of them overlap or touch. Now one more booking comes in.

Write `add_booking(blocks, new)`. Return the new list of busy blocks, sorted, and with no overlaps.

- `add_booking([[0, 20], [40, 60], [80, 90]], [50, 85])` gives `[[0, 20], [40, 90]]`
- `add_booking([[0, 20], [40, 60]], [25, 30])` gives `[[0, 20], [25, 30], [40, 60]]`
- Touching counts as one block, as before.
- `blocks` can be empty.
