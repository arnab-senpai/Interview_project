Most outages don't come from broken machines. They come from **changes** that somebody made on purpose: a new version, a new setting, a new rule. You can't stop making changes. But you can make them in a way that a mistake stays small.

## Picture a hotel

Hugo has a hotel with 40 rooms. He buys new door locks that open with a card. They're modern, the shop says they're tested, and on one door in the workshop, they work well.

```scene
all-locks
```

The mistake was small: one wrong setting in the lock. What made it a disaster was the **number of doors**. And because all old locks were gone, there was no quick way back.

## Now the real parts

Our order service runs on 40 servers. A **rule** says how an address must look. It's a line of text, and not a new program, so nobody tested it much. A tool copies it to all servers within a second.

```scene
one-rule
```

The new rule was correct. It only needed very long for some addresses. Each server got such an address sooner or later, and then it did nothing else any more.

## Why the tests didn't find it

The rule had passed all tests. That's normal: real customers write things that no test has thought of, and there are far more of them. Some mistakes only show up when real people use the change.

So the question isn't "how do I make sure that no change is ever bad?". It's this: **when a bad one comes, how many customers does it hit, and for how long?**

```bars
how-many
```

The share of customers that a mistake can hit is called the **blast radius**. That's what you make smaller now.
