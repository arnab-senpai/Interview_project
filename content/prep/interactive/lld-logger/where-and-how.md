Now "later" has come. The line should go to the screen **and** into a file. And a program wants to read it as JSON.

If all of this stands in `log`, the method gets longer with each wish: `if to_file … if to_screen … if json …`. And with each change, you may break something that worked.

## The idea: a radio station

At a radio station, somebody writes the news **once**. Then it goes out over every transmitter. Whoever puts up a new transmitter doesn't change the news. And whoever wants it in another language hires a translator, and doesn't touch the transmitters.

So there are two helpers:

- the **form** turns an entry into a line,
- the **places** write the line down.

## Watch a camera

```replay
photo
```

## Now the logger

`Plain`, `Screen` and `File` are ready. `Plain` makes the line that you know from the last step.

```task
places
```

```task
json
```

```task
broken-place
```
