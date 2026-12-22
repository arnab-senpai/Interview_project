def _setup(copies=1):
    leader = Leader()
    leader.write("address", "Andheri")
    all_copies = [Copy(leader) for _ in range(copies)]
    for copy in all_copies:
        copy.catch_up()
    return leader, all_copies, Router(leader, all_copies)

def _reads(router, user, want):
    got = router.read(user, "address")
    assert got == want, f"{user} reads {got}, expected {want}"

def test_write_goes_to_the_leader():
    """The leader has the new address, and the router remembers position 2"""
    leader, _, router = _setup()
    router.write("asha", "address", "Powai")
    assert leader.read("address") == "Powai", f"The leader has {leader.read('address')}, expected Powai"
    assert router.last.get("asha") == 2, f"For Asha it remembers {router.last.get('asha')}, expected 2"

def test_own_write_is_seen():
    """No copy has the change yet, but Asha sees it"""
    _, _, router = _setup(2)
    router.write("asha", "address", "Powai")
    _reads(router, "asha", "Powai")

def test_others_use_a_copy():
    """Ravi has written nothing, so a copy is good enough. The leader isn't asked"""
    leader, _, router = _setup()
    router.write("asha", "address", "Powai")
    _reads(router, "ravi", "Andheri")
    leader.read = lambda key: "asked the leader"
    _reads(router, "ravi", "Andheri")

def test_a_copy_that_caught_up():
    """The first copy is behind and the second isn't, so Asha reads from the second"""
    leader, copies, router = _setup(2)
    router.write("asha", "address", "Powai")
    copies[1].catch_up()
    leader.read = lambda key: "asked the leader"
    _reads(router, "asha", "Powai")
