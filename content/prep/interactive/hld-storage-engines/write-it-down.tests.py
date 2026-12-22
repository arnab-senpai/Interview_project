def _store(limit, *entries):
    store = Store(limit)
    for rider, place in entries:
        store.put(rider, place)
    File.opened = 0
    return store

def _rows(store):
    return [file.rows for file in store.files]

def test_memory_first():
    """Two entries, room for three: both are in memory, and there's no file yet"""
    store = _store(3, ("ravi", "Andheri"), ("meena", "Juhu"))
    assert store.memory == {"ravi": "Andheri", "meena": "Juhu"}, f"In memory is {store.memory}, expected both riders"
    assert store.files == [], f"There are {len(store.files)} files, expected none"

def test_full_memory_becomes_a_file():
    """The memory is full: its entries are in one file, and the memory is empty again"""
    store = _store(2, ("ravi", "Andheri"), ("meena", "Juhu"))
    assert _rows(store) == [{"ravi": "Andheri", "meena": "Juhu"}], f"The files hold {_rows(store)}"
    assert store.memory == {}, f"In memory is still {store.memory}"

def test_the_newest_file_is_first():
    """Four entries, room for two: the second file stands in front of the first"""
    store = _store(2, ("ravi", "Andheri"), ("meena", "Juhu"), ("anil", "Worli"), ("ravi", "Bandra"))
    want = [{"anil": "Worli", "ravi": "Bandra"}, {"ravi": "Andheri", "meena": "Juhu"}]
    assert _rows(store) == want, f"The files hold {_rows(store)}, expected {want}"

def test_the_newest_place_wins():
    """Ravi is in both files and then in memory, each time somewhere else"""
    store = _store(2, ("ravi", "Andheri"), ("meena", "Juhu"), ("anil", "Worli"), ("ravi", "Bandra"))
    got = [store.get(r) for r in ("ravi", "meena", "nobody")]
    assert got == ["Bandra", "Juhu", None], f"It returned {got}, expected ['Bandra', 'Juhu', None]"
    store.put("ravi", "Dadar")
    assert store.get("ravi") == "Dadar", f"It returned {store.get('ravi')}, expected Dadar, which is in memory"

def test_no_file_is_opened_for_nothing():
    """Memory first, and stop at the first file that has the rider"""
    store = _store(2, ("ravi", "Andheri"), ("meena", "Juhu"), ("anil", "Worli"), ("ravi", "Bandra"), ("sara", "Dadar"))
    for rider, want in (("sara", 0), ("ravi", 1), ("meena", 2)):
        File.opened = 0
        store.get(rider)
        assert File.opened == want, f"For {rider} it opened {File.opened} files, expected {want}"

def test_tidy_leaves_one_file():
    """Three files become one, and only the newest place of each rider is left"""
    store = _store(1, ("ravi", "Andheri"), ("meena", "Juhu"), ("ravi", "Bandra"))
    store.tidy()
    assert _rows(store) == [{"ravi": "Bandra", "meena": "Juhu"}], f"The files hold {_rows(store)}, expected one with Ravi in Bandra and Meena in Juhu"

def test_nothing_is_lost():
    """After tidying, everyone is still found, and at most one file is opened"""
    store = _store(3, *[(f"rider {k % 7}", f"place {k}") for k in range(20)])
    before = [store.get(f"rider {k}") for k in range(7)]
    store.tidy()
    after = [store.get(f"rider {k}") for k in range(7)]
    assert before == after and None not in after, f"Before it returned {before}, and after tidying {after}"
    File.opened = 0
    store.get("nobody")
    assert File.opened == 1, f"It opened {File.opened} files, expected 1"
