Version 1 is running on servers you can't change any more. So the new version has to do all the work: read what version 1 wrote, and write what version 1 can read.

The code from the ticket is in the editor, with two small helpers. Every amount that is read goes through `paise_in`, and every row that is written goes through `with_paise`. So you only have to change those two.

## Read what the old version wrote

Back in the kitchen, the day cook opens a page from last year. It says "2 cups" and nothing about grams. That isn't an error. A cup of rice is 200 grams, so the page says 400 grams in other words.

```python
def grams_in(page):
    if "grams" not in page:
        return page["cups"] * 200
    return page["grams"]

grams_in({"dish": "biryani", "cups": 2})      # gives 400
grams_in({"dish": "pulao", "grams": 450})     # gives 450
```

```task
read-old
```

## Write what the old version can read

Now the other direction. The evening cook can only read cups, so the day cook writes **both** numbers for a while.

```scene
both-numbers
```

Cups are whole numbers, so 450 grams becomes 2 cups. The evening cook gets a slightly rounded amount, as always. The day cook gets the exact one.

In Python, `{**page, ...}` makes a copy of a dict and adds or replaces fields. Everything else on the page stays, such as the name of the dish:

```python
page = {"dish": "pulao", "cups": 1}
{**page, "grams": 450, "cups": 450 // 200}    # gives {"dish": "pulao", "cups": 2, "grams": 450}
```

```task
write-both
```

## What if they disagree?

There's one trap left. The evening cook changes a recipe, and only knows about cups.

```scene
they-disagree
```

Now the page has two answers. Which one is right? The day cook always writes both, so after the day cook they always agree. **If they disagree, the evening cook was here last**, and the cups are right.

```task
trust-the-old
```
