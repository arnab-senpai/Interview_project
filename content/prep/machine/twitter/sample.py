import heapq
import itertools
from dataclasses import dataclass, field
from typing import Callable, Iterator

MAX_TEXT = 280


class TwitterError(Exception):
    """Refused, and nothing changed."""


@dataclass
class Post:
    number: int  # goes up by one with every post, so it is also the order
    user_id: str
    text: str
    at: int
    liked_by: set[str] = field(default_factory=set)

    @property
    def id(self) -> str:
        return f"post-{self.number}"

    def row(self) -> dict:
        return {"post_id": self.id, "user_id": self.user_id, "text": self.text, "at": self.at,
                "likes": len(self.liked_by)}


class User:
    def __init__(self, user_id: str) -> None:
        self.id = user_id
        self.following: set[str] = set()
        self.followers: set[str] = set()
        self._posts: dict[int, Post] = {}  # by number, so oldest first

    @property
    def post_count(self) -> int:
        return len(self._posts)

    def add(self, post: Post) -> None:
        self._posts[post.number] = post

    def remove(self, post: Post) -> None:
        del self._posts[post.number]

    def newest_first(self) -> Iterator[Post]:
        return reversed(self._posts.values())


class Timeline:
    """Merges the posts of several people, reading only as many as it needs."""

    def __init__(self, people: list[User]) -> None:
        self._people = people

    def posts(self, before: int | None = None) -> Iterator[Post]:
        merged = heapq.merge(*(p.newest_first() for p in self._people), key=lambda post: -post.number)
        return (post for post in merged if before is None or post.number < before)


class Twitter:
    def __init__(self, now: Callable[[], int]) -> None:
        self._now = now
        self._users: dict[str, User] = {}
        self._posts: dict[str, Post] = {}
        self._numbers = itertools.count(1)

    def register(self, user_id: str) -> None:
        if user_id in self._users:
            raise TwitterError(f"{user_id} is taken")
        self._users[user_id] = User(user_id)

    def post(self, user_id: str, text: str) -> str:
        user = self._user(user_id)
        if not 1 <= len(text) <= MAX_TEXT:
            raise TwitterError(f"A text has 1 to {MAX_TEXT} characters")
        post = Post(next(self._numbers), user_id, text, self._now())
        user.add(post)
        self._posts[post.id] = post
        return post.id

    def delete_post(self, user_id: str, post_id: str) -> None:
        user, post = self._user(user_id), self._post(post_id)
        if post.user_id != user_id:
            raise TwitterError("Only the writer can delete a post")
        user.remove(post)
        del self._posts[post_id]

    def follow(self, user_id: str, other_id: str) -> None:
        user, other = self._user(user_id), self._user(other_id)
        if user is other:
            raise TwitterError("Nobody can follow themselves")
        user.following.add(other_id)
        other.followers.add(user_id)

    def unfollow(self, user_id: str, other_id: str) -> None:
        user, other = self._user(user_id), self._user(other_id)
        user.following.discard(other_id)
        other.followers.discard(user_id)

    def like(self, user_id: str, post_id: str) -> None:
        self._post(post_id).liked_by.add(self._user(user_id).id)

    def unlike(self, user_id: str, post_id: str) -> None:
        self._post(post_id).liked_by.discard(self._user(user_id).id)

    def timeline(self, user_id: str, limit: int = 10) -> list[dict]:
        return self.timeline_page(user_id, limit)["posts"]

    def timeline_page(self, user_id: str, limit: int, after: int | None = None) -> dict:
        user = self._user(user_id)
        people = [user, *(self._users[f] for f in user.following)]
        found = list(itertools.islice(Timeline(people).posts(before=after), limit + 1))  # one more, to know if any is left
        page = found[:limit]
        return {"posts": [p.row() for p in page], "next": page[-1].number if len(found) > limit and page else None}

    def profile(self, user_id: str) -> dict:
        user = self._user(user_id)
        return {"posts": user.post_count, "followers": len(user.followers), "following": len(user.following)}

    def _user(self, user_id: str) -> User:
        if user_id not in self._users:
            raise TwitterError(f"There is nobody called {user_id}")
        return self._users[user_id]

    def _post(self, post_id: str) -> Post:
        if post_id not in self._posts:
            raise TwitterError(f"There is no post {post_id}")
        return self._posts[post_id]
