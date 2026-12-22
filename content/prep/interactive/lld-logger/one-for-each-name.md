A car park has many parts: gates, payment, displays. Each part wants its own logger, so that you can see in the line who wrote it.

And then something happens at the north gate, in the middle of the night. You want to see **everything** there, even DEBUG. But if you turn on DEBUG for the whole program, you drown in lines. And you can't restart it, because then the problem is gone.

## The idea: house rules

At home there's a rule: quiet after ten. It counts for the whole house. But the parents have given one room its own rule. In that room, **the rule on its door** counts, and everywhere else the one from the front door.

With names it's the same:

| Name | Has its own rule? | So this counts |
| --- | --- | --- |
| `payment` | no | the one from the front door: WARNING |
| `gate` | yes, INFO | INFO |
| `gate.north` | no | the one from `gate`: INFO |
| `gate.north.camera` | yes, DEBUG | DEBUG |

## Who gives out the loggers?

One object, `Loggers`. You ask it for a name. A logger doesn't store its level: it asks each time. So a change counts at once, also for loggers that were given out long ago.

```task
get
```

```task
family
```
