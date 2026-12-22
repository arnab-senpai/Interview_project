Thali calls an area **strong** if no area above it has more orders than it has. "Above" means every area on the way up to the root. The root is always strong.

Write `strong_areas(root)`: how many strong areas are there?

- For `Node(3, Node(1, Node(3)), Node(4, Node(1), Node(5)))` the answer is 4: the root 3, the 3 at the bottom left, the 4 and the 5.
- Equal is fine: a 3 below a 3 is strong.
- An empty map has 0. The values can also be negative.

`Node(val, left, right)` is ready, as before.
