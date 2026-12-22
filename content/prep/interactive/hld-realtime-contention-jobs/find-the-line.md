On Asha's phone, a little scooter moves over the map. Her phone holds a **line open** to a server for that. You know how this works.

But Thali has 40 such servers, and Asha's line is on one of them. Then the rider reports: "order 7 is on the way". This message arrives at **some other** server. How does it get to Asha?

- "Tell all 40 servers": 39 times for nothing, for each message.
- "Write down for each user where they are": a million entries, and they change all the time.

## The idea: the school telephone chain

If school is closed, the head doesn't call all 800 families. They call the **classes** that it concerns, and in each class somebody passes it on. The head doesn't need to know who's in which class.

Here the classes are the servers. Each server knows its own users. The hub in the middle only knows **which server wants to hear about what**.

## Now you

`Server.open` and `Server.deliver` are ready.

```task
post
```

```task
last-one
```
