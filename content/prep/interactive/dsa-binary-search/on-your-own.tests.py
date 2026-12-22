def _check(weights, days, want):
    got = min_capacity(weights, days)
    assert got == want, f"With {days} days it returned {got}, expected {want}"

def test_ten_parcels():
    """Ten parcels in five days"""
    _check([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5, 15)

def test_three_days():
    """Six parcels in three days"""
    _check([3, 2, 2, 4, 1, 4], 3, 6)

def test_one_day():
    """One day: the van takes everything"""
    _check([3, 2, 2, 4, 1, 4], 1, 16)

def test_a_day_for_each():
    """More days than parcels: the heaviest parcel decides"""
    _check([3, 2, 2, 4, 1, 4], 10, 4)
    _check([7], 1, 7)

def test_many_parcels():
    """10,000 parcels"""
    _check([(k * 37) % 500 + 1 for k in range(10_000)], 20, 125_250)
