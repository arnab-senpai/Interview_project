Before a phone can talk to Thali, it needs an address. It only knows the name `api.thali.example`. **DNS** is the phone book that turns a name into an address.

Step through it, and watch who remembers what.

```scene
dns-lookup
```

Every answer comes with a **TTL**, the time for which it may be remembered. That makes DNS fast. It's also a trap.

## The bad evening

Mumbai goes down. Thali has a second copy of everything in Hyderabad. An engineer changes the address in the phone book. Two minutes later everything is right.

But everybody who has **remembered** the old address doesn't look into the phone book again.

You set the time on a quiet day. Choose it so that both hold:

- In the worst case, customers are cut off for at most 5 minutes.
- During a normal visit of five minutes, the phone looks the address up at most 5 times. Each lookup makes someone wait.
