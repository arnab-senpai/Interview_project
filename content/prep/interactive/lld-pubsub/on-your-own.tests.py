def _chat(keep=100):
    chat = Chat(keep)
    chat.join("asha")
    chat.join("ravi")
    return chat

def _unread(chat, person, want):
    got = chat.unread(person)
    assert got == want, f"{person} has {got} unread messages, expected {want}"

def _reads(chat, person, most, want):
    got = [tuple(m) for m in chat.read(person, most)]
    assert got == want, f"{person} reads up to {most} and gets {got}, expected {want}"

def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_unread_and_read():
    """Asha writes two messages. They're unread for Ravi, and not for herself"""
    chat = _chat()
    numbers = [chat.post("asha", "hello"), chat.post("asha", "tea?")]
    assert numbers == [0, 1], f"The numbers are {numbers}, expected [0, 1]"
    _unread(chat, "ravi", 2)
    _unread(chat, "asha", 0)
    _reads(chat, "ravi", 10, [("asha", "hello"), ("asha", "tea?")])
    _unread(chat, "ravi", 0)

def test_in_small_bites():
    """Ravi reads two at a time, and his own message in between isn't shown to him"""
    chat = _chat()
    for person, text in [("asha", "a"), ("ravi", "b"), ("asha", "c"), ("asha", "d")]:
        chat.post(person, text)
    _unread(chat, "ravi", 3)
    _reads(chat, "ravi", 2, [("asha", "a"), ("asha", "c")])
    _unread(chat, "ravi", 1)
    _reads(chat, "ravi", 2, [("asha", "d")])
    _reads(chat, "ravi", 2, [])
    _reads(chat, "asha", 5, [("ravi", "b")])

def test_join_later():
    """Meena joins after the first message. Joining twice changes nothing"""
    chat = _chat()
    chat.post("asha", "old news")
    chat.join("meena")
    chat.post("asha", "fresh news")
    chat.join("meena")
    _unread(chat, "meena", 1)
    _reads(chat, "meena", 5, [("asha", "fresh news")])

def test_only_the_last_ones():
    """Room for three messages. Ravi was away, and three of five are left"""
    chat = _chat(3)
    numbers = [chat.post("asha", text) for text in "abcde"]
    assert numbers == [0, 1, 2, 3, 4], f"The numbers are {numbers}, expected [0, 1, 2, 3, 4]"
    _unread(chat, "ravi", 3)
    _reads(chat, "ravi", 1, [("asha", "c")])
    chat.post("asha", "f")
    _reads(chat, "ravi", 9, [("asha", "d"), ("asha", "e"), ("asha", "f")])

def test_delete():
    """A deleted message is no longer unread, and the numbers of the others stay"""
    chat = _chat()
    for text in "abc":
        chat.post("asha", text)
    chat.delete("asha", 1)
    _unread(chat, "ravi", 2)
    chat.delete("asha", 2)
    _reads(chat, "ravi", 9, [("asha", "a")])
    number = chat.post("asha", "d")
    assert number == 3, f"The next message has number {number}, expected 3"

def test_who_may_delete():
    """Not other people's messages, and none that isn't stored"""
    chat = _chat(2)
    chat.post("asha", "a")
    _refuses(lambda: chat.delete("ravi", 0), "If Ravi deletes Asha's message")
    chat.post("asha", "b")
    chat.post("asha", "c")
    _refuses(lambda: chat.delete("asha", 0), "If the message is no longer stored")
    _refuses(lambda: chat.delete("asha", 3), "If the message doesn't exist yet")
    _unread(chat, "ravi", 2)

def test_strangers():
    """Zoya isn't in the chat"""
    chat = _chat()
    chat.post("asha", "a")
    for name, call in [("post", lambda: chat.post("zoya", "hi")), ("unread", lambda: chat.unread("zoya")),
                       ("read", lambda: chat.read("zoya", 1)), ("delete", lambda: chat.delete("zoya", 0))]:
        _refuses(call, f"If a stranger calls {name}")
