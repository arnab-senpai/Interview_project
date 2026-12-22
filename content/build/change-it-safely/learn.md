You don't need to know anything about databases to follow this. We'll start with a recipe book in a kitchen, then swap in the real parts.

## Picture a kitchen with two cooks

Two cooks share one recipe book. The day cook has just bought a scale, and wants every recipe in grams. The evening cook has only a cup, and hasn't heard about the scale yet.

```scene
two-cooks
```

The scale is a good idea, and the day cook wrote the right number. The trouble is the **evening in between**, when one cook works the new way and the other still works the old way, from the same book.

## Now the real parts

Thali's code runs on four servers, and all four use the same table of orders. When we release a new version, we update one server at a time, so that the app never closes. This is called a **rolling release**.

```scene
rolling-release
```

So for some minutes, both versions run side by side. They write rows for each other, and they read each other's rows. Two questions decide whether customers notice:

| Question | In our release |
| --- | --- |
| Can the **new** code read what the **old** code wrote? | No. It looks for `paise`, and old rows have `amount`. |
| Can the **old** code read what the **new** code wrote? | No. It looks for `amount`, and new rows have `paise`. |

Most teams remember the first question. The second one is easy to forget, because the old code is about to go away. But it isn't gone yet, and if the release goes badly, it comes back.

## Why going back didn't help

At 8:31 the team went back to version 1. That is the right reflex, and it usually ends the trouble. This time it didn't. **You can put the old code back in a minute. The rows that the new code wrote are still there.**
