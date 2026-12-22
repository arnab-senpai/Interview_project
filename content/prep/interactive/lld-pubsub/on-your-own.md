A chat for a group. Everybody sees every message, and beside the name of the chat stands how many are unread.

Write one class, `Chat(keep)`. It stores only the last `keep` messages.

- `join(person)`: from now on, the person belongs to the chat. They see only messages that come **after** that
- `post(person, text)`: returns the number of the message. The very first has number 0, and a number is never used twice
- `unread(person)`: how many messages are waiting for this person. Their **own** don't count, and neither do deleted ones or ones that are no longer stored
- `read(person, most)`: returns up to `most` unread messages, the oldest first, as a list of pairs `(who, text)`. After that, they're read. The next call goes on from there
- `delete(person, number)`: people can delete only their own messages. Nobody sees it after that. If it's somebody else's message, or if it isn't stored any more, it's a `ValueError`

Whoever isn't in the chat gets a `ValueError` from every method except `join`. If somebody joins twice, nothing changes.
