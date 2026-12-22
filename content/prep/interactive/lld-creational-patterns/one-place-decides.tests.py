def test_makes_the_right_one():
    """The name decides which class is built"""
    factory = standard_factory()
    got = factory.make("email").send("KA-01"), factory.make("sms").send("KA-01")
    assert got == ("email to KA-01", "sms to KA-01"), f"It returned {got}"

def test_always_a_new_one():
    """Two calls give two objects"""
    factory = standard_factory()
    one, two = factory.make("sms"), factory.make("sms")
    assert isinstance(one, Sms), f"make returned {one!r}, expected an Sms object"
    assert one is not two, "Both calls returned the same object"

def test_unknown_name():
    """An unknown name fails with a message that contains it"""
    try:
        got = standard_factory().make("pigeon")
    except ValueError as e:
        assert "pigeon" in str(e), f"The message is {str(e)!r}, and it should contain the name pigeon"
        return
    raise AssertionError(f"It returned {got!r}, but it should raise a ValueError")

def test_whatsapp():
    """WhatsApp comes out of the standard factory"""
    got = standard_factory().make("whatsapp").send("KA-01")
    assert got == "whatsapp to KA-01", f"It returned {got!r}, expected 'whatsapp to KA-01'"
