You fixed it with one statement. But the interviewer asks: "Couldn't you just set the **isolation level**?"

A database can hide transactions from each other, more or less strictly:

| Level | What it promises |
| --- | --- |
| Read committed | You never see something that isn't committed yet |
| Repeatable read | You see one fixed picture, taken at the start |
| Serializable | It's as if all transactions had run one after the other |

The stricter levels have a price. The database can't look into the future. So when two transactions get in each other's way, it **stops one of them** with an error, and your code has to try again.

There's also the lock: `SELECT ... FOR UPDATE` takes the row, and everybody else waits until you're finished.

The numbers beside this text come from a small model of Diwali: 1,000 coupons, 5,000 taps. It assumes PostgreSQL's behaviour. Other databases use the same names for slightly different things, so in an interview, name the one you mean.
