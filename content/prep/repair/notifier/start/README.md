# Notifier

Sends reminders by SMS, email and push. Other services put messages in a queue. A worker takes them out, sends them, and tries again when a provider is down.

It needs Python 3.10 or later and nothing else. Run the tests from this folder:

    python -m unittest

## Where things are

| File | What it does |
|---|---|
| `notifier/service.py` | What other services call: `remind(...)` |
| `notifier/queue.py` | Jobs with a time before which they must wait |
| `notifier/worker.py` | Takes due jobs, sends them, plans the next try |
| `notifier/channels.py` | One sender per channel |
| `notifier/quiet.py` | Quiet hours: no SMS or push at night |

Times are Python `datetime` values, always passed in. Nothing in this project reads the real clock.

## Open tickets

1. **"Every reminder arrives as a push."** SMS and email customers get nothing.
2. **"The dashboard says SENT, but the provider was down."** Those messages never arrived, and nobody tried again.
3. **"We pay for one try too many."** The contract says three tries per message. The provider counts four.
4. **"The daily reminder came only on the first day."**
5. **Quiet hours are not finished.** A customer can set quiet hours, and nothing happens. The rules are in the comment in `quiet.py`.
