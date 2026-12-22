Thali runs in Mumbai. In Mumbai the app is fast. In Kolkata people write "the menu takes forever". The servers are bored, and there are no errors.

It's the **distance**. A message from Kolkata to Mumbai and back takes about 60 ms. That sounds like nothing. But a new connection needs three of them before the first byte arrives, and then 20 photos have to come.

You can't make light faster. You can only answer **from somewhere closer**.

## The idea: a corner shop

Nobody drives to the factory for a packet of tea. The shop around the corner has it on the shelf. If it doesn't, it orders it once, and the next customer takes it from the shelf.

## Watch the shop

```replay
corner-shop
```

## Now the photos

A company with such "shops" in many cities is called a **CDN**, a content delivery network. You write one of its servers.

Copies of photos are different from tea in one way: they can be **out of date**. So the origin says how long each copy may be used.

```task
keep-a-copy
```

```task
too-old
```
