def test_two_codes():
    """DOSA-50 and dosa50 are the same code"""
    got = group_codes(["DOSA-50", "idli20", "dosa50", "Idli 20"])
    assert got == [["DOSA-50", "dosa50"], ["idli20", "Idli 20"]], f"It returned {got}"

def test_one_of_each():
    """Codes that differ stay apart"""
    got = group_codes(["DOSA50", "DOSA5", "DOSA"])
    assert got == [["DOSA50"], ["DOSA5"], ["DOSA"]], f"It returned {got}"

def test_no_codes():
    """No codes, no groups. A single code, one group"""
    got = group_codes([]), group_codes(["A1"])
    assert got == ([], [["A1"]]), f"It returned {got[0]} and {got[1]}"

def test_many_codes():
    """60,000 codes"""
    got = group_codes([f"Code-{i % 30_000}" for i in range(60_000)])
    assert len(got) == 30_000, f"It returned {len(got)} groups, expected 30,000"
