## What to build

A small Twitter that keeps everything in memory. No database, no web server.

- People register, post short texts, and follow each other.
- A person's **timeline** shows their own posts and the posts of everybody they follow, newest first.
- People like posts. A person can delete their own posts.

## What the tests call

Start from an empty file. The tests use one class, `Twitter`. Everything behind it is your design.

```python
class TwitterError(Exception): ...   # raise this for anything that is refused

class Twitter:
    def __init__(self, now): ...
    def register(self, user_id: str): ...
    def post(self, user_id: str, text: str) -> str: ...
    def delete_post(self, user_id: str, post_id: str): ...
    def follow(self, user_id: str, other_id: str): ...
    def unfollow(self, user_id: str, other_id: str): ...
    def like(self, user_id: str, post_id: str): ...
    def unlike(self, user_id: str, post_id: str): ...
    def timeline(self, user_id: str, limit: int = 10) -> list[dict]: ...
    def profile(self, user_id: str) -> dict: ...
```

| Call | What it does |
|---|---|
| `now()` | Given to you. Returns the time in whole seconds. Two posts can have the same second. |
| `post` | Returns the new post's id. A text has 1 to 280 characters. |
| `delete_post` | Only the person who wrote it may delete it. |
| `follow`, `unfollow`, `like`, `unlike` | Doing one of these a second time changes nothing and is not an error. Nobody can follow themselves. |
| `timeline` | At most `limit` posts: `[{"post_id", "user_id", "text", "at", "likes"}]`. `likes` is a number. For posts of the same second, the one made later comes first. |
| `profile` | `{"posts": int, "followers": int, "following": int}` |

When something is refused, raise `TwitterError` and **change nothing**. That includes people and posts that do not exist.

## How this is judged

Working features come first. Then the reviewer asks what happens when somebody follows hundreds of busy people. A timeline of 10 should not have to look at every post ever written.

A plan that works for many people: 10 minutes to list the classes, 20 minutes to a timeline of your own posts, 25 minutes for follows and likes, the rest for deletes, edge cases and speed.
