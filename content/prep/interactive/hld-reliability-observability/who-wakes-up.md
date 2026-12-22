It's 3 a.m., and the phone rings: "Processor at 91 percent on server 7." You get up, look, and everything is fine. The next night, the same. In the third week, you switch the phone off. And that's the night on which nobody can order any more.

**An alarm that rings for nothing is worse than none.**

## The idea: smoke, and not warmth

A smoke detector doesn't care how warm the oven is. It rings when there's smoke, because then somebody is really in danger. And it doesn't ring for one second of steam from the kettle.

So look at what the **customers** feel: orders that fail. And ask how fast the budget is running out.

- The budget allows 1 error in 1,000 orders.
- Right now, it's 20 in 1,000.
- So it's burning **20 times too fast**. A month's budget would be gone after a day and a half.

## Now the alarm

Once a minute, `minute(requests, errors)` is called. That part is ready.

```task
burn
```

```task
ring
```
