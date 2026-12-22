def _plan(notes, amount, want):
    got = plan(dict(notes), amount)
    assert got == want, f"{amount} from the notes {notes}: it returned {got}, expected {want}"

def test_large_notes_first():
    """2700 from a full machine. And 1200, when only one 500 is left"""
    _plan({2000: 5, 500: 5, 200: 5, 100: 5}, 2700, {2000: 1, 500: 1, 200: 1})
    _plan({500: 1, 200: 2, 100: 9}, 1200, {500: 1, 200: 2, 100: 3})

def test_machine_stays_the_same():
    """It only plans. All notes are still in the machine, whether it works or not"""
    for amount in (700, 900):
        notes = {500: 1, 100: 2}
        plan(notes, amount)
        assert notes == {500: 1, 100: 2}, f"After planning {amount}, the machine has {notes}, expected {{500: 1, 100: 2}}"

def test_impossible():
    """More than there is, and an amount that no notes can make"""
    _plan({500: 1, 100: 2}, 800, None)
    _plan({500: 3, 200: 3}, 300, None)

def test_without_the_large_note():
    """600 from one 500 and three 200s"""
    _plan({500: 1, 200: 3}, 600, {200: 3})

def test_one_large_note_less():
    """1100 from three 500s and four 200s: one 500 is right, and not two"""
    _plan({500: 3, 200: 4}, 1100, {500: 1, 200: 3})
    _plan({2000: 1, 500: 3, 200: 4}, 3100, {2000: 1, 500: 1, 200: 3})
