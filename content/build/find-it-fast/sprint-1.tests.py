ROWS = [(f"c{(n * 37) % 60:02d}", n, 100 + n) for n in range(1, 301)]

def _filled(rows=ROWS):
    store = OrderHistory(Files())
    for row in rows:
        store.add(*row)
    return store

def _reads(files):
    pages, real = [], files.read
    files.read = lambda name, page: (pages.append(page), real(name, page))[1]
    return pages

def test_there_is_a_sorted_copy():
    """The file "by-customer" holds every order, in sorted order"""
    got = _filled().files.read_all("by-customer")
    assert len(got) == len(ROWS), f'"by-customer" has {len(got)} of {len(ROWS)} orders'
    assert got == sorted(ROWS), '"by-customer" is not in sorted order'

def test_the_right_page():
    """first_page finds the page where each customer starts"""
    files = Files()
    files.write("sorted", sorted(ROWS))
    store = OrderHistory(files)
    for customer in ("c00", "c17", "c30", "c59"):
        want = next(p for p in range(files.pages("sorted")) if customer in [r[0] for r in files.read("sorted", p)])
        got = store.first_page("sorted", customer)
        assert got == want, f"{customer} starts on page {want}, and first_page gave {got}"

def test_the_right_page_in_a_few_reads():
    """In a file of 30 pages, first_page reads 5 or fewer"""
    files = Files()
    files.write("sorted", sorted(ROWS))
    pages = _reads(files)
    OrderHistory(files).first_page("sorted", "c41")
    assert pages, "first_page has not read a page yet"
    assert len(pages) <= 5, f"it read {len(pages)} pages: {pages}"

def test_every_order_is_found():
    """Each customer sees all their orders, oldest first"""
    store = _filled()
    for customer in ("c00", "c23", "c59"):
        want, got = [r for r in ROWS if r[0] == customer], store.find(customer)
        assert got == want, f"{customer} has {len(want)} orders, and find gave {got}"
    assert store.find("nobody") == [], "a customer without orders should get an empty list"

def test_find_reads_few_pages():
    """With 30 pages of orders, find reads 8 or fewer"""
    store = _filled()
    pages = _reads(store.files)
    store.find("c23")
    assert len(pages) <= 8, f"it read {len(pages)} pages"

def test_no_orders_yet():
    """The very first customer, with no orders saved, gets an empty list"""
    assert OrderHistory(Files()).find("c01") == []
