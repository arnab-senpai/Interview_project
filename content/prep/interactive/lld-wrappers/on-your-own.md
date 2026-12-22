When a car leaves, five parts are needed: the camera, the tickets, the price rule, the payment and the barrier. The kiosk calls all five. So does the app, and so does the attendant's screen. One of them lifts the barrier **before** the payment.

Write a class `ExitDesk(reader, tickets, rule, gateway, barrier)` with one method, `leave(photo, vehicle)`.

The parts are ready:

- `reader.read(photo)` returns the plate.
- `tickets.hours(plate)` returns the hours, and `tickets.close(plate)` closes the ticket.
- `rule.fee(vehicle, hours)` returns the fee.
- `gateway.pay(fee, plate)` returns `True` or `False`.
- `barrier.lift()` opens the barrier.

What `leave` does:

- If the payment works: close the ticket, lift the barrier, and return `"KA-01 paid 100"`.
- If it doesn't: the ticket stays open and the barrier stays down. Return `"KA-01: payment failed"`.
