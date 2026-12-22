import sqlite3


def redeem(db, customer):
    row = db.execute("SELECT used, cap FROM coupon").fetchone()
    used, cap = row
    if used >= cap:
        return False
    # Right here, somebody else can come in.
    db.execute("UPDATE coupon SET used = used + 1")
    db.execute("INSERT INTO redemptions VALUES (?)", (customer,))
    return True
