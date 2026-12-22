Each rider at Thali works on fixed days: `"Mon Tue Fri"`. For the summer party, the office wants to know: how many **pairs** of riders have **no** day in common?

Write `never_meet(riders)`. `riders` is a list of texts, with the days separated by spaces: `Mon Tue Wed Thu Fri Sat Sun`.

```python
never_meet(["Mon Tue", "Wed", "Tue Wed"])      # 1: the first and the second
```

- A rider without any day has the empty text `""`. They never meet anybody.
- There can be **20,000 riders**. So you can't compare each one with every other one.
