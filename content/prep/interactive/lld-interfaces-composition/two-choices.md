**The next request:** companies with many cars don't want 200 messages a day. They want them collected and sent in the evening.

So there are now two choices: **which channel**, and **now or later**. If you put both into class names, you get this:

| | Now | In the evening |
| --- | --- | --- |
| Email | `EmailNow` | `EmailBatched` |
| SMS | `SmsNow` | `SmsBatched` |
| Push | `PushNow` | `PushBatched` |

Every new channel means two more classes, and the code that collects messages is copied into each of them.

## Watch it on a different problem

An alarm clock has two choices too: what it plays, and how often.

```replay
alarm
```

## Now the notifier

The two channels are ready to use. You write the second part.

```task
now-or-later
```

```task
put-together
```
