"""PostgreSQL for full stack; explicit SQLite fallback for lightweight testing."""
import os, sqlite3
from contextlib import contextmanager
from pathlib import Path
DATABASE_URL = os.getenv("DATABASE_URL", "")
SQLITE_PATH = os.getenv("SQLITE_PATH", "orderflow.sqlite")
BACKEND = "postgresql" if DATABASE_URL else "sqlite"

def connect():
    if DATABASE_URL:
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(DATABASE_URL, row_factory=dict_row)
    c = sqlite3.connect(SQLITE_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def execute(c, sql, args=()):
    return c.execute(sql.replace("?", "%s") if DATABASE_URL else sql, args)

@contextmanager
def transaction(write=False):
    c = connect()
    try:
        if write:
            # Serialize local demo writes to guarantee consistent inventory and idempotency.
            execute(c, "SELECT pg_advisory_xact_lock(71203)" if DATABASE_URL else "BEGIN IMMEDIATE")
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()

def one(c, sql, args=()):
    r=execute(c,sql,args).fetchone()
    return dict(r) if r else None

def rows(c, sql, args=()):
    return [dict(r) for r in execute(c,sql,args).fetchall()]

SCHEMA = [
"""CREATE TABLE IF NOT EXISTS customers (id TEXT PRIMARY KEY, name TEXT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, name TEXT NOT NULL, price_cents INTEGER NOT NULL CHECK(price_cents>0), initial_stock INTEGER NOT NULL CHECK(initial_stock>=0), stock INTEGER NOT NULL CHECK(stock>=0 AND stock<=initial_stock))""",
"""CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id), status TEXT NOT NULL CHECK(status IN ('PENDING','SHIPPED','DELIVERED','CANCELLED')), total_cents INTEGER NOT NULL CHECK(total_cents>0), idem_key TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(customer_id,idem_key))""",
"""CREATE TABLE IF NOT EXISTS order_items (order_id TEXT NOT NULL REFERENCES orders(id), sku TEXT NOT NULL REFERENCES products(sku), quantity INTEGER NOT NULL CHECK(quantity>0), unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents>0), PRIMARY KEY(order_id,sku))""",
"""CREATE TABLE IF NOT EXISTS order_events (id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders(id), status TEXT NOT NULL, occurred_at TEXT NOT NULL, request_id TEXT NOT NULL)""",
]

def initialize():
    with transaction(write=True) as c:
        for sql in SCHEMA: execute(c,sql)

def seed():
    with transaction(write=True) as c:
        for table in ["order_events","order_items","orders","products","customers"]:
            execute(c,f"DELETE FROM {table}")
        for data in [("C-101","Alex North"),("C-102","Jordan Lake"),("C-103","Sam River")]:
            execute(c,"INSERT INTO customers VALUES (?,?)",data)
        for data in [("SKU-100","Wireless Headphones",7999,20,17),("SKU-200","USB Cable",1299,30,27),("SKU-300","Travel Backpack",4999,10,9),("SKU-400","Desk Lamp",2999,5,5)]:
            execute(c,"INSERT INTO products VALUES (?,?,?,?,?)",data)
        # Three consuming orders and one cancelled historical order.
        fixtures=[
            ("OF-1001","C-101","PENDING",15998,"SKU-100",2,7999,"2026-01-01T10:00:00Z"),
            ("OF-1002","C-102","SHIPPED",3897,"SKU-200",3,1299,"2026-01-02T10:00:00Z"),
            ("OF-1003","C-101","DELIVERED",4999,"SKU-300",1,4999,"2026-01-03T10:00:00Z"),
            ("OF-1004","C-103","CANCELLED",2999,"SKU-400",1,2999,"2026-01-04T10:00:00Z"),
            ("OF-1005","C-102","PENDING",7999,"SKU-100",1,7999,"2026-01-05T10:00:00Z")
        ]
        for oid,cid,status,total,sku,qty,price,stamp in fixtures:
            execute(c,"INSERT INTO orders VALUES (?,?,?,?,?,?,?)",(oid,cid,status,total,"seed-"+oid,stamp,stamp))
            execute(c,"INSERT INTO order_items VALUES (?,?,?,?)",(oid,sku,qty,price))
            execute(c,"INSERT INTO order_events VALUES (?,?,?,?,?)",("EV-"+oid,oid,status,stamp,"seed"))
