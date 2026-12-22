class _Step:
    """Writes down what happens to it."""
    def __init__(self, name, diary, says_no=False, falls=0):
        self.name, self.diary, self.says_no, self.falls = name, diary, says_no, falls

    def do(self, order):
        if self.says_no:
            raise No(self.name)
        self.diary.append(f"do {self.name}")

    def undo(self, order):
        self.diary.append(f"undo {self.name}")
        if self.falls:
            self.falls -= 1
            raise ConnectionError("no answer")

def _diary(got, want):
    assert got == want, f"This happened: {got}, expected {want}"

def test_all_say_yes():
    """Three yeses: it returns "confirmed", and nothing is undone"""
    diary = []
    got = Saga([_Step(n, diary) for n in "abc"]).run("o1")
    assert got == "confirmed", f"It returned {got}, expected confirmed"
    _diary(diary, ["do a", "do b", "do c"])

def test_a_no_ends_it():
    """The second step says no: it returns "cancelled", and the third is never asked"""
    diary = []
    got = Saga([_Step("a", diary), _Step("b", diary, says_no=True), _Step("c", diary)]).run("o1")
    assert got == "cancelled", f"It returned {got}, expected cancelled"
    assert "do c" not in diary, "The third step ran, although the second had said no"

def test_the_kitchen_is_closed():
    """The money is free again, and the dish is, too"""
    menu, payments = Menu(5), Payments()
    Saga([menu, payments, Restaurant(open=False)]).run("o1")
    assert payments.held == [], f"Money is still held for {payments.held}"
    assert menu.portions == 5, f"The menu has {menu.portions} portions, expected 5"

def test_last_one_first():
    """a, b and c are done, and d says no. Then c, b and a are undone, and d isn't"""
    diary = []
    Saga([_Step(n, diary) for n in "abc"] + [_Step("d", diary, says_no=True)]).run("o1")
    _diary(diary, ["do a", "do b", "do c", "undo c", "undo b", "undo a"])

def test_undo_is_tried_again():
    """The payment company doesn't answer twice, and then it does"""
    payments = Payments(busy=2)
    saga = Saga([payments, Restaurant(open=False)])
    saga.run("o1")
    assert payments.held == [], f"Money is still held for {payments.held}. Try again when there's no answer"
    assert saga.stuck == [], f"{saga.stuck} counts as stuck, although the third try worked"

def test_a_person_has_to_look():
    """b can't be undone after three tries. It's noted, and a is undone all the same"""
    diary = []
    saga = Saga([_Step("a", diary), _Step("b", diary, falls=99), _Step("c", diary, says_no=True)])
    saga.run("o1")
    _diary(diary, ["do a", "do b", "undo b", "undo b", "undo b", "undo a"])
    assert saga.stuck == ["b"], f"Stuck is {saga.stuck}, expected ['b']"
