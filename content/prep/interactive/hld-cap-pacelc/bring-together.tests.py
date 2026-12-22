def _liked(city, times):
    likes = Likes(city)
    for _ in range(times):
        likes.like()
    return likes

def _total(likes, want, when):
    got = likes.total()
    assert got == want, f"{when}, {likes.city} says {got} likes, expected {want}"

def test_own_line():
    """Three likes in Mumbai stand on Mumbai's own line"""
    mumbai = _liked("mumbai", 3)
    _total(mumbai, 3, "After three likes")
    assert isinstance(mumbai.likes, dict), f"self.likes is {mumbai.likes!r}, expected a dictionary from a city to a number"
    assert mumbai.likes.get("mumbai") == 3, f"self.likes is {mumbai.likes}, expected 3 for mumbai"

def test_merge():
    """7 in Mumbai and 3 in Kolkata. After both have merged, both say 10"""
    mumbai, kolkata = _liked("mumbai", 7), _liked("kolkata", 3)
    mumbai.merge(kolkata)
    kolkata.merge(mumbai)
    _total(mumbai, 10, "After the merge")
    _total(kolkata, 10, "After the merge")

def test_merge_twice():
    """The same news arrives twice, and an old one comes late. Nothing is counted twice"""
    mumbai, kolkata = _liked("mumbai", 7), _liked("kolkata", 3)
    for _ in range(3):
        mumbai.merge(kolkata)
    _total(mumbai, 10, "After three merges with the same news")
    kolkata.like()
    mumbai.merge(kolkata)
    kolkata.merge(mumbai)
    mumbai.merge(kolkata)
    _total(mumbai, 11, "After one more like in Kolkata")
    _total(kolkata, 11, "After one more like in Kolkata")

def test_three_cities():
    """Delhi hears of Mumbai only through Kolkata"""
    mumbai, kolkata, delhi = _liked("mumbai", 5), _liked("kolkata", 2), _liked("delhi", 1)
    kolkata.merge(mumbai)
    delhi.merge(kolkata)
    _total(delhi, 8, "After hearing from Kolkata")

def test_unlike():
    """Three likes, and one is taken back"""
    mumbai = _liked("mumbai", 3)
    mumbai.unlike()
    _total(mumbai, 2, "After taking one back")

def test_unlike_survives_a_merge():
    """Kolkata still knows the old number. The like that was taken back doesn't return"""
    mumbai, kolkata = _liked("mumbai", 3), _liked("kolkata", 1)
    kolkata.merge(mumbai)
    mumbai.unlike()
    kolkata.unlike()
    mumbai.merge(kolkata)
    kolkata.merge(mumbai)
    _total(mumbai, 2, "After both have taken one back and merged")
    _total(kolkata, 2, "After both have taken one back and merged")
