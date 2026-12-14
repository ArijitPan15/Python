"""SQLite atomic balance transfer example.

Run: python -m unittest discover -s examples/sqlite_transfer -v
Amounts are integer cents. Each transfer owns its transaction; callers must
not have an active transaction. This is a local educational example, not a
production payment system. It does not implement idempotency or authentication.
"""
import sqlite3
import unittest


def transfer(db, sender, receiver, amount):
    """Move positive integer cents or roll back both updates."""
    if type(amount) is not int or amount <= 0 or sender == receiver:
        raise ValueError("invalid transfer")
    if db.in_transaction:
        raise RuntimeError("transfer requires its own transaction")
    db.execute("BEGIN IMMEDIATE")
    try:
        debit = db.execute(
            "UPDATE accounts SET balance = balance - ? "
            "WHERE id = ? AND balance >= ?", (amount, sender, amount))
        if debit.rowcount != 1:
            raise ValueError("missing sender or insufficient balance")
        credit = db.execute(
            "UPDATE accounts SET balance = balance + ? WHERE id = ?",
            (amount, receiver))
        if credit.rowcount != 1:
            raise ValueError("missing receiver")
        db.commit()
    except BaseException:
        db.rollback()
        raise


class TransferTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE accounts (id INTEGER PRIMARY KEY, "
                        "balance INTEGER NOT NULL CHECK(balance >= 0 "
                        "AND typeof(balance) = 'integer'))")
        self.db.executemany("INSERT INTO accounts VALUES (?, ?)",
                            [(1, 1000), (2, 200)])
        self.db.commit()

    def balances(self):
        return self.db.execute(
            "SELECT balance FROM accounts ORDER BY id").fetchall()

    def test_success(self):
        transfer(self.db, 1, 2, 300)
        self.assertEqual(self.balances(), [(700,), (500,)])

    def test_missing_receiver_rolls_back_debit(self):
        with self.assertRaises(ValueError):
            transfer(self.db, 1, 99, 300)
        self.assertEqual(self.balances(), [(1000,), (200,)])

    def test_insufficient_funds(self):
        with self.assertRaises(ValueError):
            transfer(self.db, 1, 2, 1001)
        self.assertEqual(self.balances(), [(1000,), (200,)])

    def test_invalid_amounts(self):
        for amount in (0, -1, True, 1.5):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                transfer(self.db, 1, 2, amount)

    def test_existing_transaction_is_preserved(self):
        self.db.execute("UPDATE accounts SET balance = 900 WHERE id = 1")
        with self.assertRaises(RuntimeError):
            transfer(self.db, 1, 2, 100)
        self.assertTrue(self.db.in_transaction)
        self.db.rollback()
        self.assertEqual(self.balances(), [(1000,), (200,)])


if __name__ == "__main__":
    unittest.main()
