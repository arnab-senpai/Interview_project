**The test team has had enough.** Each time they test the exit desk, a real driver gets a real email, and the ticket database fills up with rubbish.

The reason is two lines in `ExitDesk`: it **builds** its own mailer and its own database. Nobody outside can give it anything else.

## Watch it on a different problem

This greeter needs to know what time it is. How do you test the morning greeting in the afternoon?

```replay
clock
```

## Now the exit desk

`Mailer`, `Database` and `MemoryStore` are ready to use. `MemoryStore` has the same method as `Database`, but only keeps tickets in a list.

```task
take-the-parts
```

```task
your-fakes
```
