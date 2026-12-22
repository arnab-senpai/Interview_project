The lock and the door work together. But before you build that, ask a simpler question: **do you need a lock at all?**

You want each rider to be paid once a day. You can say exactly that to a database: a table `payouts` in which the pair (rider, day) may exist only **once**. Whoever wants to pay a rider writes the row first. If the row is there already, somebody else is doing it.

Then it doesn't matter how many machines run at the same time, or who freezes.

But one thing is left. The row is written, and then the machine dies **before** it has called the bank. Now everybody thinks the rider has been paid. So somebody has to look for rows that never got finished.

## Three bad nights

The numbers beside this text go through three nights with your settings: one on which a machine freezes, one on which a machine dies in the middle, and one on which the bank does the transfer but its answer gets lost.

- Nobody is paid twice, and nobody is forgotten.
- After a crash, it goes on within a minute.
