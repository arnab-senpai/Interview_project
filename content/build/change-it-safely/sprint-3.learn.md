Every row has both fields now. You could stop here, and many teams do. Then every new colleague asks which field is the right one, and sooner or later somebody uses the wrong one. So finish the job: stop writing `amount`, and take it out of the table.

This is the step that can't be undone for version 1. We take it slowly, in an order where each step can still be reversed.

```scene
one-way-door
```

## First, read rows without the old field

Rows without `amount` don't exist yet, but they will in a minute. So first the code learns to read them, and only then may anyone write them. **Readers first, writers second.**

Your `paise_in` compares the two fields. When there's no `amount`, there is nothing to compare, and the paise are right.

```task
read-new
```

## Then, a switch

You could release a version 3 that no longer writes `amount`. But a release takes minutes, and so does going back. A **switch** in the database takes effect at once, on every server, in both directions.

```scene
the-switch
```

`self.table.paise_only` is that switch. The same small change does two jobs: new orders are written without the old field, and `rewrite` takes it out of the old ones, because it uses `with_paise` too.

```task
the-switch
```

## Last, a check before the door

People are bad at knowing whether everything is finished. A server gets forgotten, or an old one changes a row that the backfill had already passed. So let the code look.

The check in the kitchen would be: does everyone have a scale, and does every page already look the way we'd write it today?

```python
def finished(page):
    return page == {**page, "grams": page.get("cups", 0) * 200}

finished({"cups": 2, "grams": 400})    # gives True
finished({"cups": 3, "grams": 400})    # gives False
finished({"cups": 3})                  # gives False
```

If rewriting a page would change nothing, that page is finished. You have `with_paise` and `paise_in`, so you can ask exactly this about each row.

```task
ready
```
