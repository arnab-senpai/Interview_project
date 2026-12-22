When a car leaves CityPark, the driver gets a receipt by email. Now some drivers want an SMS, and the app team wants push messages.

Many people would write `class EmailNotifier`, and then `class SmsNotifier(EmailNotifier)`. But then a notifier **is** an email notifier, for ever. A driver who changes their mind needs a new object of another class.

## The idea: a lamp and its bulb

Nobody sells "a lamp of the warm kind" and "a lamp of the blue kind". A lamp has a **socket**. You put in the bulb you like, and next year you put in another one.

- The socket is the **interface**: any bulb that fits is fine.
- The lamp **has** a bulb. It **is** not a bulb.

## Watch the lamp

```replay
lamp
```

## Now the receipts

```task
two-channels
```

```task
notifier-has-one
```
