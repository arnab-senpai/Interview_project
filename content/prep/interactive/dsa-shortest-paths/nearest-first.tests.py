MUMBAI = [["Andheri", "Juhu", 10], ["Juhu", "Bandra", 15], ["Bandra", "Worli", 10], ["Andheri", "Worli", 70]]

def _times(roads, start, want):
    got = fastest(roads, start)
    assert got == want, f"From {start} it returned {got}, expected {want}"

def test_detour_is_quicker():
    """Three short roads are quicker than one long one"""
    _times(MUMBAI, "Andheri", {"Andheri": 0, "Juhu": 10, "Bandra": 25, "Worli": 35})
    _times(MUMBAI, "Bandra", {"Bandra": 0, "Worli": 10, "Juhu": 15, "Andheri": 25})
    _times([["A", "B", 9], ["A", "D", 2], ["D", "B", 3], ["B", "C", 1]], "A", {"A": 0, "D": 2, "B": 5, "C": 6})

def test_not_reachable():
    """What can't be reached isn't in the dict"""
    _times([["A", "B", 5], ["C", "D", 1]], "A", {"A": 0, "B": 5})

def test_big_city():
    """10,000 hubs on a map of 100 × 100"""
    roads = [[r * 100 + c, r * 100 + c + 1, 3] for r in range(100) for c in range(99)]
    roads += [[r * 100 + c, r * 100 + c + 100, 1] for r in range(99) for c in range(100)]
    got = fastest(roads, 0)
    assert len(got) == 10000 and got[9999] == 99 * 3 + 99, f"The far corner has {got.get(9999)}, expected 396"

def test_way():
    """From the start to the goal, with both of them in the list"""
    for start, goal, want in (("Andheri", "Worli", ["Andheri", "Juhu", "Bandra", "Worli"]), ("Worli", "Juhu", ["Worli", "Bandra", "Juhu"]), ("Juhu", "Juhu", ["Juhu"])):
        got = fastest_way(MUMBAI, start, goal)
        assert got == want, f"From {start} to {goal} it returned {got}, expected {want}"

def test_no_way():
    """Two parts that aren't connected"""
    got = fastest_way([["A", "B", 5], ["C", "D", 1]], "A", "D")
    assert got == [], f"It returned {got}, expected []"
