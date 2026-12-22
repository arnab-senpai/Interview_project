You're moving house. In a box there are things, and perhaps more boxes, and in those as well.

A box is a **list**. A thing is a **number**: its weight in kilos. For example, `[3, [1, 1], []]` is a box with a thing of 3 kilos, a box with two small things, and an empty box.

Write three functions:

- `weight(box)`: how much does it weigh altogether? Each box itself weighs **1** kilo as well. For the example it's 8: three boxes, and 5 kilos of things
- `depth(box)`: how many boxes do you have to open at most, one inside the other, until you've seen everything? For `[]` and for `[3]` it's 1, and for the example it's 2
- `tidy(box)`: returns a **new** box without empty boxes. A box in which there are only empty boxes counts as empty, too. The outermost box always stays, even if it's empty. The old box isn't changed, and the order stays the same

`isinstance(x, list)` tells you if something is a box.
