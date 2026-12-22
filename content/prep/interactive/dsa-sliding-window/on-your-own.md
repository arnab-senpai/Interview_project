Thali keeps one entry per day: `True` if a delivery was late that day, `False` if everything was on time.

Write `longest_good_spell(late, k)`: the length of the longest run of days in a row with **at most `k`** late days.

- `longest_good_spell([False, True, False, False, True, False], 1)` gives `4`
- `longest_good_spell([True, True], 0)` gives `0`
- There can be 200,000 days, so trying every start and end is too slow.
