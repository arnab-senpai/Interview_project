import sqlite3


def pay(db, customer, order_id, amount):
    try:
        with db:
            paid = db.execute(
                "UPDATE wallets SET balance = balance - ?"
                " WHERE customer = ? AND balance >= ?",
                (amount, customer, amount))
            if paid.rowcount == 0:
                return False
            db.execute("INSERT INTO ledger VALUES (?, ?, ?)",
                       (order_id, customer, -amount))
            return True
    except sqlite3.IntegrityError:
        return False
