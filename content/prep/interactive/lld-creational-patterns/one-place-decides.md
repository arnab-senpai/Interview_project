CityPark sends receipts by email or SMS, as the driver likes. So the exit gate has this:

```python
if wish == "email":
    channel = Email()
elif wish == "sms":
    channel = Sms()
```

The monthly invoice has the same lines, and so does the "forgot your ticket" page. When SMS gets a new class, somebody changes two of the three places.

Everyone who wants to **use** a channel also has to know **how to choose** the class.

## The idea: the front desk

In a hotel you don't look for a plumber. You call the front desk and say "the tap drips". They know whom to send.

## Watch the front desk

```replay
front-desk
```

## Now the channels

```task
registry
```

```task
whatsapp
```
