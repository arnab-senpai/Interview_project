**Diwali, 8 p.m.** Thali sends a message to a million customers: ₹100 off for the first **1,000** orders, one for each customer. Thousands tap in the same second.

The next morning, finance counts **1,137** coupons. 41 customers have two.

Here's the code. It looks right, and every test was green:

```python
used, cap = db.execute("SELECT used, cap FROM coupon").fetchone()
if used < cap:
    db.execute("UPDATE coupon SET used = used + 1")
```

Look at what happens when two people come at the same moment, with 999 coupons gone. The picture counts the rows of `redemptions` and has no counter, but it's the same mistake.

```scene
coupon-race
```

## The idea: one clerk

Two people ask the clerk "is there still one left?" The clerk says yes to both, and both go to the shelf. That's how you get into trouble.

Don't ask. Say: "**Give me one if there is one.**" The clerk does it in one movement, and nobody can come in between.

The database is that clerk. Thali has 13 servers, but only one database.

## Now you

The tables are real, in a small database that runs in your browser:

- `coupon(used, cap)` has one row.
- `redemptions(customer PRIMARY KEY)` has one row for each coupon that was given out.

```task
never-too-many
```

```task
once-each
```
