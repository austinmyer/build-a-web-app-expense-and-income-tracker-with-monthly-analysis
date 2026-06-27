import os
import sqlite3
from contextlib import closing
from datetime import datetime
from typing import List, Optional, Dict, Any

DB_PATH = os.environ.get("FINANCE_DB_PATH", os.path.join("data", "finance.db"))


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    with closing(conn.cursor()) as cur:
        cur.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    with closing(conn.cursor()) as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL COLLATE NOCASE,
                entry_type TEXT NOT NULL CHECK(entry_type IN ('income','expense')),
                UNIQUE(name, entry_type)
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY,
                amount REAL NOT NULL CHECK(amount>0),
                date TEXT NOT NULL,
                description TEXT,
                entry_type TEXT NOT NULL CHECK(entry_type IN ('income','expense')),
                category_id INTEGER NOT NULL,
                FOREIGN KEY(category_id) REFERENCES categories(id)
            )
            """
        )
        conn.commit()


def seed_default_categories(conn: sqlite3.Connection) -> None:
    expense = [
        "Food",
        "Rent",
        "Utilities",
        "Transport",
        "Entertainment",
        "Healthcare",
        "Education",
        "Shopping",
        "Travel",
        "Other",
    ]
    income = [
        "Salary",
        "Bonus",
        "Freelance",
        "Investments",
        "Gift",
        "Other",
    ]
    with closing(conn.cursor()) as cur:
        for name in expense:
            cur.execute(
                "INSERT OR IGNORE INTO categories(name, entry_type) VALUES(?, 'expense')",
                (name,),
            )
        for name in income:
            cur.execute(
                "INSERT OR IGNORE INTO categories(name, entry_type) VALUES(?, 'income')",
                (name,),
            )
        conn.commit()


def ensure_db_ready() -> None:
    conn = get_connection()
    try:
        init_db(conn)
        seed_default_categories(conn)
    finally:
        conn.close()


# Helper functions

def get_categories(entry_type: str) -> List[sqlite3.Row]:
    if entry_type not in ("income", "expense"):
        raise ValueError("entry_type must be 'income' or 'expense'")
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            cur.execute(
                "SELECT id, name FROM categories WHERE entry_type=? ORDER BY name",
                (entry_type,),
            )
            return cur.fetchall()
    finally:
        conn.close()


def ensure_category(name: str, entry_type: str) -> int:
    if not name:
        raise ValueError("Category name required")
    if entry_type not in ("income", "expense"):
        raise ValueError("entry_type must be 'income' or 'expense'")
    name = name.strip()
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            cur.execute(
                "INSERT OR IGNORE INTO categories(name, entry_type) VALUES(?, ?)",
                (name, entry_type),
            )
            conn.commit()
            cur.execute(
                "SELECT id FROM categories WHERE name=? AND entry_type=?",
                (name, entry_type),
            )
            row = cur.fetchone()
            assert row is not None
            return int(row["id"])
    finally:
        conn.close()


def add_entry(amount: float, date: str, description: Optional[str], entry_type: str, category_name: str) -> int:
    if entry_type not in ("income", "expense"):
        raise ValueError("entry_type must be 'income' or 'expense'")
    if amount <= 0:
        raise ValueError("Amount must be > 0")
    # validate date format
    datetime.strptime(date, "%Y-%m-%d")
    category_id = ensure_category(category_name, entry_type)
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            cur.execute(
                """
                INSERT INTO entries(amount, date, description, entry_type, category_id)
                VALUES(?,?,?,?,?)
                """,
                (amount, date, description, entry_type, category_id),
            )
            conn.commit()
            return int(cur.lastrowid)
    finally:
        conn.close()


def update_entry(entry_id: int, amount: float, date: str, description: Optional[str], entry_type: str, category_name: str) -> None:
    if entry_type not in ("income", "expense"):
        raise ValueError("entry_type must be 'income' or 'expense'")
    if amount <= 0:
        raise ValueError("Amount must be > 0")
    datetime.strptime(date, "%Y-%m-%d")
    category_id = ensure_category(category_name, entry_type)
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            cur.execute(
                """
                UPDATE entries SET amount=?, date=?, description=?, entry_type=?, category_id=?
                WHERE id=?
                """,
                (amount, date, description, entry_type, category_id, entry_id),
            )
            if cur.rowcount == 0:
                raise KeyError("Entry not found")
            conn.commit()
    finally:
        conn.close()


def delete_entry(entry_id: int) -> None:
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            cur.execute("DELETE FROM entries WHERE id=?", (entry_id,))
            if cur.rowcount == 0:
                raise KeyError("Entry not found")
            conn.commit()
    finally:
        conn.close()


def get_entry(entry_id: int) -> Optional[sqlite3.Row]:
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            cur.execute(
                """
                SELECT e.id, e.amount, e.date, e.description, e.entry_type, e.category_id, c.name AS category_name
                FROM entries e
                JOIN categories c ON e.category_id = c.id
                WHERE e.id=?
                """,
                (entry_id,),
            )
            row = cur.fetchone()
            return row
    finally:
        conn.close()


def list_entries() -> List[sqlite3.Row]:
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            cur.execute(
                """
                SELECT e.id, e.amount, e.date, e.description, e.entry_type, c.name AS category_name
                FROM entries e
                JOIN categories c ON e.category_id = c.id
                ORDER BY e.date DESC, e.id DESC
                """
            )
            return cur.fetchall()
    finally:
        conn.close()


def get_monthly_summary(year: int, month: int) -> Dict[str, Any]:
    ym = f"{year:04d}-{month:02d}"
    conn = get_connection()
    try:
        with closing(conn.cursor()) as cur:
            # totals
            cur.execute(
                "SELECT IFNULL(SUM(amount),0) AS total FROM entries WHERE entry_type='income' AND substr(date,1,7)=?",
                (ym,),
            )
            total_income = float(cur.fetchone()["total"])
            cur.execute(
                "SELECT IFNULL(SUM(amount),0) AS total FROM entries WHERE entry_type='expense' AND substr(date,1,7)=?",
                (ym,),
            )
            total_expense = float(cur.fetchone()["total"])
            # by category for income
            cur.execute(
                """
                SELECT c.name AS category, SUM(e.amount) AS amount
                FROM entries e JOIN categories c ON e.category_id=c.id
                WHERE e.entry_type='income' AND substr(e.date,1,7)=?
                GROUP BY c.name
                ORDER BY amount DESC
                """,
                (ym,),
            )
            by_cat_income = [
                {"category": row["category"], "amount": float(row["amount"])} for row in cur.fetchall()
            ]
            # by category for expense
            cur.execute(
                """
                SELECT c.name AS category, SUM(e.amount) AS amount
                FROM entries e JOIN categories c ON e.category_id=c.id
                WHERE e.entry_type='expense' AND substr(e.date,1,7)=?
                GROUP BY c.name
                ORDER BY amount DESC
                """,
                (ym,),
            )
            by_cat_expense = [
                {"category": row["category"], "amount": float(row["amount"])} for row in cur.fetchall()
            ]

            net = total_income - total_expense
            return {
                "year": year,
                "month": month,
                "ym": ym,
                "total_income": total_income,
                "total_expense": total_expense,
                "net": net,
                "by_category_income": by_cat_income,
                "by_category_expense": by_cat_expense,
            }
    finally:
        conn.close()
