# == Pages ==
def _page(app, after=None, limit=2):
    page = app.timeline_page("asha", limit, after)
    assert page is not None and "posts" in page and "next" in page, "timeline_page() must return a dict with posts and next"
    return [r["text"] for r in page["posts"]], page["next"]


def _five():
    app, clock = new_app("asha", "ravi")
    app.follow("asha", "ravi")
    posts = [say(app, clock, "ravi" if n % 2 else "asha", str(n)) for n in range(1, 6)]
    return app, clock, posts


def test_pages_cover_everything():
    """The pages together are the whole timeline, and the last one says so"""
    app, clock, _ = _five()
    one, after = _page(app)
    two, after = _page(app, after)
    three, end = _page(app, after)
    expect("pages 1, 2 and 3", [one, two, three], [["5", "4"], ["3", "2"], ["1"]])
    expect("next on the last page", end, None)


def test_a_full_last_page():
    """The last page can be full, and its next is still None"""
    app, clock, posts = _five()
    app.delete_post("ravi", posts[0])
    one, after = _page(app)
    two, end = _page(app, after)
    expect("page 2", two, ["3", "2"])
    expect("next when nothing older is left", end, None)


def test_new_posts_do_not_shift_pages():
    """A post that arrives while scrolling does not repeat an old one"""
    app, clock, _ = _five()
    one, after = _page(app)
    say(app, clock, "ravi", "new")
    two, _ = _page(app, after)
    expect("page 2 after a new post (a position from the top would show 4 again)", two, ["3", "2"])


def test_deleting_the_last_seen_post():
    """The last post of a page is deleted, and the next page still starts in the right place"""
    app, clock, posts = _five()
    one, after = _page(app)
    app.delete_post("asha", posts[3])
    two, _ = _page(app, after)
    expect("page 2 after post 4 was deleted", two, ["3", "2"])


def test_pages_split_the_same_second():
    """A page may end between two posts of the same second"""
    app, clock = new_app("asha")
    for n in range(4):
        app.post("asha", str(n))
    one, after = _page(app)
    two, _ = _page(app, after)
    expect("both pages", one + two, ["3", "2", "1", "0"])
