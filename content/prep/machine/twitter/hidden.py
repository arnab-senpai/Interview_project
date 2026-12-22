# == Refusals ==
def test_unknown_people_and_posts():
    """People and posts that do not exist are refused"""
    app, clock = new_app("asha")
    refused("a post by somebody who never registered", lambda: app.post("ghost", "hi"))
    refused("following somebody who never registered", lambda: app.follow("asha", "ghost"))
    refused("liking a post that does not exist", lambda: app.like("asha", "no-such-post"))
    refused("the timeline of somebody who never registered", lambda: app.timeline("ghost"))
    expect("asha's profile after the refusals", app.profile("asha"), {"posts": 0, "followers": 0, "following": 0})


def test_text_length():
    """A text of 280 characters is fine; 0 and 281 are refused"""
    app, clock = new_app("asha")
    say(app, clock, "asha", "x" * 280)
    refused("an empty text", lambda: app.post("asha", ""))
    refused("281 characters", lambda: app.post("asha", "x" * 281))
    expect("asha's posts", app.profile("asha")["posts"], 1)


def test_following_yourself():
    """Nobody can follow themselves"""
    app, clock = new_app("asha")
    refused("asha follows asha", lambda: app.follow("asha", "asha"))


def test_registering_twice():
    """Registering a name twice is refused and keeps the first person's posts"""
    app, clock = new_app("asha")
    say(app, clock, "asha", "still here")
    refused("asha is taken", lambda: app.register("asha"))
    expect("asha's timeline", texts(app, "asha"), ["still here"])


# == Doing it twice ==
def test_twice_counts_once():
    """A second follow or like by the same person changes nothing"""
    app, clock = new_app("asha", "ravi")
    post = say(app, clock, "asha", "hello")
    for _ in range(2):
        app.follow("ravi", "asha")
        app.like("ravi", post)
    expect("asha's followers", app.profile("asha")["followers"], 1)
    expect("likes", app.timeline("asha")[0]["likes"], 1)
    expect("ravi sees the post once", texts(app, "ravi"), ["hello"])


def test_undo_without_do():
    """An unfollow or unlike that undoes nothing is not an error"""
    app, clock = new_app("asha", "ravi")
    post = say(app, clock, "asha", "hello")
    app.unfollow("ravi", "asha")
    app.unlike("ravi", post)
    expect("likes", app.timeline("asha")[0]["likes"], 0)


# == Time ==
def test_same_second():
    """For posts of the same second, the later one comes first, whoever wrote it"""
    app, clock = new_app("asha", "ravi")
    app.follow("asha", "ravi")
    app.post("ravi", "first")
    app.post("asha", "second")
    app.post("ravi", "third")
    expect("asha's timeline", texts(app, "asha"), ["third", "second", "first"])


def test_follow_shows_older_posts():
    """A new follow brings the older posts too"""
    app, clock = new_app("asha", "ravi")
    say(app, clock, "ravi", "old")
    say(app, clock, "asha", "mine")
    app.follow("asha", "ravi")
    expect("asha's timeline", texts(app, "asha"), ["mine", "old"])


def test_deletes_do_not_shorten_the_page():
    """Deleted posts make room for older ones"""
    app, clock = new_app("asha")
    posts = [say(app, clock, "asha", str(n)) for n in range(6)]
    for p in posts[3:]:
        app.delete_post("asha", p)
    expect("a page of 3 after deleting the 3 newest", texts(app, "asha", 3), ["2", "1", "0"])


def test_a_deleted_post_cannot_be_liked():
    """A deleted post cannot be liked or deleted again"""
    app, clock = new_app("asha", "ravi")
    post = say(app, clock, "asha", "gone")
    app.delete_post("asha", post)
    refused("liking a deleted post", lambda: app.like("ravi", post))
    refused("deleting it twice", lambda: app.delete_post("asha", post))
    expect("asha's posts", app.profile("asha")["posts"], 0)


# == Speed ==
def test_many_busy_people():
    """A timeline of 10 is quick for somebody who follows 250 busy people"""
    people = [f"p{n}" for n in range(250)]
    app, clock = new_app("asha", *people)
    for p in people:
        app.follow("asha", p)
    for n in range(200):
        for p in people:
            app.post(p, "x")
        clock.at += 1
    begin, done = perf_counter(), 0
    while done < 400 and perf_counter() - begin < 1.5:
        rows = app.timeline("asha", 10)
        done += 1
    expect("rows on the page", len(rows), 10)
    assert done == 400, (f"only {done} of 400 timelines were ready in 1.5 seconds. There are 50,000 posts and you need 10. "
                         "Each person's posts are already in order, so look only at the newest few of each")
