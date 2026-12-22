Thali has many servers, and each writes its own log. Each log is sorted by time. For a report you need **one** log, sorted by time.

Write `merge_logs(logs)`. `logs` is a list of lists of numbers (the times), and each list is sorted. Return one sorted list.

- `merge_logs([[1, 4, 9], [2, 3], [5]])` gives `[1, 2, 3, 4, 5, 9]`
- Some logs may be empty, and there may be no logs at all.
- The same time can be in several logs. Keep all of them.
- Putting everything into one list and sorting it would work. But use what you know: each list is sorted already.
