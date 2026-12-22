Nobody takes anything out of the list. After a year, there are millions of cars in it, and the memory is full.

So old messages have to go. But careful: a bookmark says "number 57". If you throw the first 50 out of the list, then message 57 suddenly stands at place 7. All bookmarks would point to the wrong place.

## The idea: page numbers are printed on the page

Tear the first fifty pages out of a book. On the next page, it still says **51**. The page number belongs to the page, and not to its place in the pile.

So remember one more number: which one is the **first that's still there**?

| What | Value |
| --- | --- |
| `self.first` | 50 |
| `self.log` | the messages 50, 51, 52, … |
| message 57 | is at place 57 − 50 = 7 |

## Who's too slow?

If a reader's bookmark is at 40, then ten messages are gone. It can't change that. But it should notice.

```task
keep
```

```task
missed
```
