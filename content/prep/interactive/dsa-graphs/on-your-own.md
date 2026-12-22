Each door in the Thali office has a code word with four letters. For safety, the code may change by only **one letter** at a time, and every word on the way has to be on the list of allowed words.

Write `fewest_changes(start, goal, words)`. It returns the fewest changes from `start` to `goal`.

- `fewest_changes("cold", "warm", ["cord", "card", "ward", "warm"])` returns 4: cold, cord, card, ward, warm.
- `goal` has to be on the list, but `start` doesn't.
- If there's no way, return -1. If both are the same, return 0.

There can be 5,000 words. All of them have the same length and only small letters.
