import sqlite3


def redeem(db, customer):
    try:
        with db:
            taken = db.execute(
                "UPDATE coupon SET used = used + 1 WHERE used < cap")
            if taken.rowcount == 0:
                return False
            db.execute("INSERT INTO redemptions VALUES (?)", (customer,))
            return True
    except sqlite3.IntegrityError:
        return False
