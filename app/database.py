"""Synthetic retail bank database."""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path


def build(path: str) -> None:
    rng = random.Random(7)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).unlink(missing_ok=True)
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE customers(customer_id INTEGER PRIMARY KEY, name TEXT, city TEXT, email TEXT, phone TEXT);
        CREATE TABLE accounts(account_id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers,
            account_type TEXT, balance REAL, opened_on TEXT);
        CREATE TABLE transactions(txn_id INTEGER PRIMARY KEY, account_id INTEGER REFERENCES accounts,
            txn_date TEXT, amount REAL, txn_type TEXT, channel TEXT);
    """)
    cities = ["Pune", "Mumbai", "Nashik", "Delhi", "Bengaluru"]
    for i in range(1, 101):
        con.execute("INSERT INTO customers VALUES(?,?,?,?,?)",
                    (i, f"Customer {i:03d}", rng.choice(cities), f"c{i}@example.com", f"00000{i:05d}"))
    for i in range(1, 151):
        con.execute("INSERT INTO accounts VALUES(?,?,?,?,?)",
                    (i, rng.randint(1, 100), rng.choice(["SAVINGS", "CURRENT"]),
                     round(rng.uniform(1000, 500000), 2), str(date(2022, 1, 1) + timedelta(rng.randrange(1400)))))
    for i in range(1, 3001):
        con.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?)",
                    (i, rng.randint(1, 150), str(date(2026, 1, 1) + timedelta(rng.randrange(180))),
                     round(rng.uniform(50, 50000), 2), rng.choice(["DEBIT", "CREDIT"]),
                     rng.choice(["UPI", "NEFT", "CARD", "ATM"])))
    con.executescript("""
        CREATE TABLE branches(branch_id INTEGER PRIMARY KEY, city TEXT, region TEXT);
        CREATE TABLE loans(loan_id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers,
            branch_id INTEGER REFERENCES branches, loan_type TEXT, principal REAL, status TEXT);
    """)
    for i, city in enumerate(cities, start=1):
        con.execute("INSERT INTO branches VALUES(?,?,?)", (i, city, "North" if city == "Delhi" else "South" if city == "Bengaluru" else "West"))
    for i in range(1, 81):
        con.execute("INSERT INTO loans VALUES(?,?,?,?,?,?)",
                    (i, rng.randint(1, 100), rng.randint(1, 5), rng.choice(["HOME", "AUTO", "PERSONAL"]),
                     round(rng.uniform(50000, 5000000), 2), rng.choice(["ACTIVE", "ACTIVE", "CLOSED", "DEFAULT"])))
    con.commit()
    con.close()
