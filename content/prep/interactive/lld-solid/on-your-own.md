A library wants to remind people of late books.

Write two classes:

- `WeeklyFine(per_week)`, with `fine(days)`: the fine for a book that is `days` days late. Each week that has **started** counts, so 1 day is one week and 8 days are two.
- `Reminders(loans, fines, messenger)`, with `run(today)`:
  - `loans.late(today)` gives a list of `(name, title, days)`
  - For each of them, call `messenger.send(name, text)`, where the text looks like `"Malgudi Days is 8 days late. Fine: Rs 20"`
  - If sending fails with an error, go on with the next person
  - It returns how many messages were sent

`loans` and `messenger` come from our tests, and we also bring our own fines.
