The mobile team joins the call.

> People scroll. We need the timeline in pages: `timeline_page(user_id, limit, after=None)`. It returns `{"posts": [...], "next": ...}`, and the rows look like those of `timeline`. We send `next` back as `after` to get the following page. When no older post is left, `next` is `None`. While somebody scrolls, new posts arrive and old ones are deleted. Nobody may see a post twice, or miss one, because of that.

What you use for `next` is your choice. The app only stores it and sends it back.
