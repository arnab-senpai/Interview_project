def _all(got, want):
    assert isinstance(got, list), f"It returned {got}, expected a list of combinations"
    assert sorted(map(sorted, got)) == sorted(map(sorted, want)), f"It returned {got}, expected {want}"

def test_three():
    """Three add-ons have 8 combinations"""
    _all(combos(["Raita", "Papad", "Lassi"]),
         [[], ["Raita"], ["Papad"], ["Lassi"], ["Raita", "Papad"], ["Raita", "Lassi"], ["Papad", "Lassi"], ["Raita", "Papad", "Lassi"]])

def test_none_and_one():
    """With nothing on the menu there's still one: the empty one"""
    _all(combos([]), [[]])
    _all(combos(["Raita"]), [[], ["Raita"]])

def test_how_many():
    """Ten add-ons have 1,024, and all are different"""
    got = combos(list("abcdefghij"))
    assert len(got) == 1024, f"It returned {len(got)} combinations, expected 1024"
    assert len({tuple(sorted(c)) for c in got}) == 1024, "Some combinations are there twice"

def test_budget():
    """Exactly 60 is still fine"""
    _all(cheap_combos([20, 40, 60, 80], 60), [[], [20], [40], [60], [20, 40]])
    _all(cheap_combos([20, 40], 10), [[]])

def test_stops_early():
    """5,000 dishes, and only the first two are cheap enough"""
    class Prices(list):
        looks = 0
        def __getitem__(self, k):
            Prices.looks += 1
            return super().__getitem__(k)
    got = cheap_combos(Prices([10, 20] + [500 + k for k in range(5000)]), 30)
    _all(got, [[], [10], [20], [10, 20]])
    assert Prices.looks < 100, f"You looked at {Prices.looks} prices. Stop the loop at the first one that's too much"
