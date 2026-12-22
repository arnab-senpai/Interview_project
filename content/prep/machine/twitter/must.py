# == Posting ==
def test_own_posts_newest_first():
    """Your own posts are on your timeline, newest first"""
    app, clock = new_app("asha")
    say(app, clock, "asha", "one")
    say(app, clock, "asha", "two")
    expect("asha's timeline", texts(app, "asha"), ["two", "one"])


def test_a_row_has_every_field():
    """A timeline row has the id, the writer, the text, the time and the likes"""
    app, clock = new_app("asha")
    post = say(app, clock, "asha", "hello")
    expect("timeline()", app.timeline("asha"),
           [{"post_id": post, "user_id": "asha", "text": "hello", "at": 1001, "likes": 0}])


def test_the_limit():
    """The timeline stops at the limit, which is 10 when it is not given"""
    app, clock = new_app("asha")
    for n in range(12):
        say(app, clock, "asha", str(n))
    expect("rows with limit 3", texts(app, "asha", 3), ["11", "10", "9"])
    expect("number of rows without a limit", len(app.timeline("asha")), 10)


# == Following ==
def test_follow_mixes_posts_by_time():
    """The posts of people you follow are mixed in by time"""
    app, clock = new_app("asha", "ravi", "meera")
    app.follow("asha", "ravi")
    say(app, clock, "ravi", "r1")
    say(app, clock, "asha", "a1")
    say(app, clock, "meera", "m1")
    say(app, clock, "ravi", "r2")
    expect("asha's timeline (she does not follow meera)", texts(app, "asha"), ["r2", "a1", "r1"])
    expect("ravi's timeline (he follows nobody)", texts(app, "ravi"), ["r2", "r1"])


def test_unfollow():
    """After an unfollow their posts are gone from your timeline"""
    app, clock = new_app("asha", "ravi")
    app.follow("asha", "ravi")
    say(app, clock, "ravi", "r1")
    app.unfollow("asha", "ravi")
    expect("asha's timeline", texts(app, "asha"), [])


def test_profile_counts():
    """The profile counts posts, followers and people followed"""
    app, clock = new_app("asha", "ravi", "meera")
    app.follow("asha", "ravi")
    app.follow("meera", "ravi")
    say(app, clock, "ravi", "r1")
    expect("ravi's profile", app.profile("ravi"), {"posts": 1, "followers": 2, "following": 0})
    expect("asha's profile", app.profile("asha"), {"posts": 0, "followers": 0, "following": 1})


# == Likes ==
def test_likes_are_counted():
    """Likes are counted, and an unlike takes one away"""
    app, clock = new_app("asha", "ravi")
    post = say(app, clock, "asha", "hello")
    app.like("ravi", post)
    app.like("asha", post)
    expect("likes after two people", app.timeline("asha")[0]["likes"], 2)
    app.unlike("ravi", post)
    expect("likes after one unlike", app.timeline("asha")[0]["likes"], 1)


# == Deleting ==
def test_delete_removes_the_post():
    """A deleted post is gone from every timeline"""
    app, clock = new_app("asha", "ravi")
    app.follow("ravi", "asha")
    say(app, clock, "asha", "keep")
    post = say(app, clock, "asha", "typo")
    app.delete_post("asha", post)
    expect("asha's timeline", texts(app, "asha"), ["keep"])
    expect("ravi's timeline", texts(app, "ravi"), ["keep"])


def test_only_the_writer_deletes():
    """Nobody can delete another person's post"""
    app, clock = new_app("asha", "ravi")
    post = say(app, clock, "asha", "mine")
    refused("ravi deletes asha's post", lambda: app.delete_post("ravi", post))
    expect("asha's timeline", texts(app, "asha"), ["mine"])
