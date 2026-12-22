**Marketing has a question.** Which coupon codes were used most? But the same code arrives as `DOSA-50`, `dosa50` and `Dosa 50`, so counting them as they are gives nonsense.

You could compare every pair of codes and ask "are these the same?" That's a loop inside a loop again.

## The idea: pigeonholes

A sorting office doesn't compare letters with each other. Each letter has a postcode, and the postcode says **which pigeonhole** it goes in. Letters that belong together meet there by themselves.

So give each thing a **key**. Things that belong together must get the same key, and other things must not:

| Typed | Key |
| --- | --- |
| `DOSA-50` | `dosa50` |
| `Dosa 50` | `dosa50` |
| `idli20` | `idli20` |

There's no example to watch this time. You know the loop: work out the key, then put the thing in its pigeonhole.

```task
group-codes
```
