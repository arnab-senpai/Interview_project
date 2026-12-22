def test_confirm_comes_after_sync():
    """When the customer is told, nothing is still waiting in the cache"""
    disk, unsafe = Disk(), []
    store = OrderStore(disk, lambda order_id: unsafe.append(order_id) if disk._cached else None)
    store.place("o1", 250)
    store.place("o2", 480)
    assert not unsafe, f"{unsafe[0]} was confirmed while its data was still in the cache"

def test_orders_survive_a_normal_restart():
    """After a normal restart, a new store finds every order"""
    disk = Disk()
    store = OrderStore(disk, lambda order_id: None)
    store.place("o1", 250)
    store.place("o2", 480)
    found = OrderStore(disk, lambda order_id: None).orders
    assert found == {"o1": 250, "o2": 480}, f"after the restart orders is {found}"

def test_the_file_grows_by_one_line_per_order():
    """Placing an order adds to the file and leaves the earlier part alone"""
    disk = Disk()
    store = OrderStore(disk, lambda order_id: None)
    store.place("o1", 250)
    before = disk.read()
    store.place("o2", 480)
    assert disk.read().startswith(before) and len(disk.read()) > len(before), "the second order rewrote the first one's data"

def test_a_half_written_order_is_ignored():
    """A line cut in half is skipped, and the orders before it are kept"""
    disk = Disk()
    store = OrderStore(disk, lambda order_id: None)
    store.place("o1", 250)
    whole = disk.read()
    store.place("o2", 480)
    line = disk.read()[len(whole):]
    for keep in range(1, len(line) - 1):
        found = OrderStore(Disk(whole + line[:keep]), lambda order_id: None).orders
        assert found == {"o1": 250}, f"with the file ending in {line[:keep]!r}, orders is {found}"

def test_orders_after_a_half_written_line_are_kept():
    """An order placed after the repair is still there at the next restart"""
    disk = Disk()
    store = OrderStore(disk, lambda order_id: None)
    store.place("o1", 250)
    whole = disk.read()
    store.place("o2", 480)
    torn = Disk(disk.read()[:len(whole) + 4])
    OrderStore(torn, lambda order_id: None).place("o3", 610)
    found = OrderStore(torn, lambda order_id: None).orders
    assert found == {"o1": 250, "o3": 610}, f"orders is {found}, expected o1 and o3"
