**2 a.m. at Thali.** Customers log in with a code sent by text message, and each text costs about 20 paise. A script is asking for codes for thousands of phone numbers. Some people wake up to a hundred texts, and Thali pays for all of them.

You need a rule such as "3 at once is fine, but not a hundred". The usual one is the **token bucket**.

## The idea: a bucket of tokens

- Each request takes **one token** out of the bucket. If the bucket is empty, the request is refused.
- Tokens **drip back** at a steady rate.
- The bucket has a **size**, so quiet hours don't save up a huge pile.

So there are two numbers, and they mean different things. The **size** is how much you allow at once. The **refill** is how much you allow in the long run.

Try it before you read on. There are three things to do beside this text.

## Watch it stop the attack

This is the same bucket at 2 a.m., for one phone number:

```scene
otp-bucket
```

## Why not simply count per minute?

"At most 100 each minute" has a hole in it. A script sends 100 at 0:59 and 100 more at 1:01. Each minute looks fine, but 200 requests came within two seconds. A bucket has no such edge, because it never starts again from full.
