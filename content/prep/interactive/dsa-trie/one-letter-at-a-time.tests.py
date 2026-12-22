def _is(got, want, what):
    assert got == want, f"{what} returned {got}, expected {want}"

def test_add():
    """The words come out again"""
    for names in (["dal"], ["dosa", "dal", "idli"], ["do", "dosa"], ["dosa", "do"]):
        got = words(build(*names))
        assert got == sorted(names), f"After adding {names}, the trie has {got}"

def test_shared_beginning():
    """dosa and dose share three nodes, and don't get them twice"""
    root = build("dosa", "dose")
    count, todo = 0, [root]
    while todo:
        node = todo.pop()
        count += 1
        todo += node.kids.values()
    assert count == 6, f"The trie has {count} nodes, expected 6: the root, d, o, s, a and e"
    assert words(build("dal", "dal")) == ["dal"], "The same word added twice should be there once"

def test_has():
    """dos is only the beginning of a dish"""
    root = ready("dosa", "do")
    for word, want in (("dosa", True), ("do", True), ("dos", False), ("dosas", False), ("x", False)):
        _is(has(root, word), want, f"has({word!r})")

def test_begins():
    """The whole word is a beginning, too"""
    root = ready("dosa", "idli")
    for typed, want in (("d", True), ("dos", True), ("dosa", True), ("dosas", False), ("da", False), ("idl", True)):
        _is(begins(root, typed), want, f"begins({typed!r})")
