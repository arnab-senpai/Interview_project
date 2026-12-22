The service comes back on its own now. In the second evening, though, the problem is a different one. For a whole minute, 60 requests arrive every second, and the service can do 40. No trick makes more of it. **Some have to be refused.** Your code refuses whoever comes when the line is full, and that hits a third of the checkouts.

## Not all of them are equally important

On the snowy morning, two kinds of calls come in:

```scene
who-first
```

At Thali, a **checkout** is a customer who wants to pay for dinner. A **menu** is somebody who has a look. If one of them has to be refused, it should be the menu.

You don't need a second line for that. Let menus in only when the line is nearly empty, and checkouts until it's full. The last places are then always free for checkouts.

```python
places = {"sick child": 10, "timetable": 2}
waiting = 4
waiting < places["sick child"]    # gives True
waiting < places["timetable"]     # gives False
```

```task
checkouts-first
```

## Something is better than nothing

Now almost half of the menus are refused, and those customers see an error. But a menu rarely changes. The app has seen it a minute ago.

```scene
note-on-the-door
```

So keep the last answer, and show it if the service can't give you a new one. It may be a bit old. For a menu, that's much better than an error. This is called a **fallback**.

```python
notes = {}
notes["is there school?"] = "No, too much snow"

notes.get("is there school?")    # gives "No, too much snow"
notes.get("is my son there?")    # gives None
```

Not everything can be answered from a note. If a customer pays, and you say "yes" from memory, no order has been placed. For a checkout, an honest error is the only right answer.

```task
show-the-kept-one
```
