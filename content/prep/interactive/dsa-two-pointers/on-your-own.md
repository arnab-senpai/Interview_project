Thali wants to hang a banner between two poles in a street. `poles` holds the height of each pole, and the poles stand one metre apart.

A banner between two poles is as **wide** as the distance between them and as **high** as the shorter one. Other poles in between don't matter.

Write `biggest_banner(poles)`: the largest area a banner can have.

- `biggest_banner([1, 8, 6, 2, 5, 4, 8, 3, 7])` gives `49`: the poles with heights 8 and 7 are 7 metres apart
- `biggest_banner([4, 4])` gives `4`
- There can be 100,000 poles, so trying every pair is too slow.
