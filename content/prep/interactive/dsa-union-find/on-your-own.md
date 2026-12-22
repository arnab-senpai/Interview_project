Each account at Thali has a list of details: phone numbers and emails. If two accounts have **one** detail in common, they belong to the same person. And that can go on: if A shares one with B, and B another one with C, all three are one person.

Write `people(accounts)`. It returns one list for each person, with all their details, sorted. The people themselves are sorted, too.

```python
people([["98-1", "a@x"], ["98-2"], ["a@x", "b@x"]])
# [["98-1", "a@x", "b@x"], ["98-2"]]
```

Each account has at least one detail. There can be 20,000 accounts.
