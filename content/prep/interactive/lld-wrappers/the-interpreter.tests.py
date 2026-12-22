def test_pays_in_paise():
    """180 rupees go over as 18,000 paise"""
    sdk = QuickPay()
    got = QuickPayAdapter(sdk).pay(180, "T-1")
    assert sdk.txns == {"T-1": 18000}, f"QuickPay got {sdk.txns}, expected 18000 paise for T-1"
    assert got is True, f"It returned {got}, expected True"

def test_declined():
    """Any other state means that it didn't work"""
    for state in ("DECLINED", "PENDING"):
        got = QuickPayAdapter(QuickPay(state)).pay(50, "T-2")
        assert got is False, f"For {state} it returned {got}, expected False"

def test_error_is_translated():
    """The library's error comes out as PaymentFailed"""
    try:
        got = QuickPayAdapter(QuickPay()).pay(0, "T-3")
    except PaymentFailed as error:
        assert "QP-400" in str(error), f"The text is {str(error)!r}. Keep the text of their error"
        return
    except QuickPayError:
        raise AssertionError("QuickPayError came out. Your callers don't know that one")
    raise AssertionError(f"It returned {got}, but it should raise PaymentFailed")
