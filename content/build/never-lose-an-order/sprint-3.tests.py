def test_settings_are_on_the_class():
    """BATCH and MAX_WAIT_MS are class settings, so you can try other values later"""
    assert isinstance(getattr(OrderStore, "BATCH", None), int), "add BATCH = 20 to the class"
    assert isinstance(getattr(OrderStore, "MAX_WAIT_MS", None), (int, float)), "add MAX_WAIT_MS = 10 to the class"

def test_a_full_group_shares_one_sync():
    """A full group of orders costs one sync, and everyone in it is told"""
    disk, told, syncs = Disk(), [], []
    real = disk.sync
    disk.sync = lambda: (syncs.append(1), real())
    store = OrderStore(disk, told.append)
    orders = [f"o{i}" for i in range(1, OrderStore.BATCH + 1)]
    for order_id in orders:
        store.place(order_id, 250)
    assert told == orders, f"{len(told)} of {len(orders)} customers were told"
    assert len(syncs) == 1, f"the group used {len(syncs)} syncs"

def test_nobody_is_told_early():
    """While a group is still filling, nobody is told"""
    disk, unsafe = Disk(), []
    store = OrderStore(disk, lambda order_id: unsafe.append(order_id) if disk._cached else None)
    for i in range(OrderStore.BATCH + 3):
        store.place(f"o{i}", 250)
    store.tick(1000)
    assert not unsafe, f"{unsafe[0]} was confirmed while its data was still in the cache"

def test_a_lone_order_does_not_wait_forever():
    """One order on a quiet evening is confirmed once MAX_WAIT_MS has passed, and not before"""
    told = []
    store = OrderStore(Disk(), told.append)
    store.place("o1", 250)
    store.tick(0)
    assert told == [], "o1 was confirmed before its wait was over"
    store.tick(OrderStore.MAX_WAIT_MS)
    assert told == ["o1"], "o1 is still waiting after MAX_WAIT_MS"

def test_orders_survive_a_normal_restart():
    """After a flush and a restart, a new store finds every order"""
    disk = Disk()
    store = OrderStore(disk, lambda order_id: None)
    store.place("o1", 250)
    store.place("o2", 480)
    store.tick(1000)
    found = OrderStore(disk, lambda order_id: None).orders
    assert found == {"o1": 250, "o2": 480}, f"after the restart orders is {found}"
