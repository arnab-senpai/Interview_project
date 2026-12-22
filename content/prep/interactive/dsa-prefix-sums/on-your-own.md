A restaurant wants to know its longest balanced stretch.

`days` has one letter for each day: `"T"` if the orders were on time, and `"L"` if they were late.

Write `longest_balanced(days)`: the length of the longest stretch of neighbours with **as many** `"T"` as `"L"`.

- `longest_balanced("TTLTLLT")` gives `6`: the first six letters are three T and three L
- `longest_balanced("TTT")` gives `0`
- There can be 200,000 days, so trying every stretch is too slow.
