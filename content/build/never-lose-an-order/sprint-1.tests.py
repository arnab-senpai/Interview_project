def test_orders_are_in_the_file():
    """The file holds every order after it is placed"""
    disk = Disk()
    store = OrderStore(disk, lambda order_id: None)
    store.place("o1", 250)
    store.place("o2", 480)
    text = disk.read()
    missing = [part for part in ("o1", "250", "o2", "480") if part not in text]
    assert not missing, f"the file is {text!r}, without {missing[0]}"

def test_every_customer_is_told():
    """Each order is confirmed once"""
    told = []
    store = OrderStore(Disk(), told.append)
    store.place("o1", 250)
    store.place("o2", 480)
    assert told == ["o1", "o2"], f"confirm() was called with {told}, expected ['o1', 'o2']"

def test_orders_survive_a_normal_restart():
    """After a normal restart, a new store finds every order"""
    disk = Disk()
    store = OrderStore(disk, lambda order_id: None)
    store.place("o1", 250)
    store.place("o2", 480)
    again = OrderStore(disk, lambda order_id: None)
    assert again.orders == {"o1": 250, "o2": 480}, f"after the restart orders is {again.orders}"

def test_first_start_has_no_file():
    """The very first start, with an empty disk, works"""
    assert OrderStore(Disk(), lambda order_id: None).orders == {}

def test_a_restarted_store_keeps_working():
    """Orders from before and after a restart are all there"""
    disk = Disk()
    OrderStore(disk, lambda order_id: None).place("o1", 250)
    OrderStore(disk, lambda order_id: None).place("o2", 480)
    found = OrderStore(disk, lambda order_id: None).orders
    assert found == {"o1": 250, "o2": 480}, f"after two restarts orders is {found}"
