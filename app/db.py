"""SQLite storage. Every row is scoped by `user` (the shopkeeper's WhatsApp number)."""
import json, sqlite3, time
from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS products(
  id INTEGER PRIMARY KEY, user TEXT, name TEXT, unit TEXT DEFAULT 'piece',
  stock REAL DEFAULT 0, cost_price REAL DEFAULT 0, sale_price REAL DEFAULT 0,
  UNIQUE(user,name));
CREATE TABLE IF NOT EXISTS parties(
  id INTEGER PRIMARY KEY, user TEXT, name TEXT, type TEXT,   -- customer | supplier
  balance REAL DEFAULT 0,  -- customer: they owe us (+). supplier: we owe them (+)
  UNIQUE(user,name,type));
CREATE TABLE IF NOT EXISTS tx(
  id INTEGER PRIMARY KEY, user TEXT, ts REAL, kind TEXT,  -- sale|purchase|expense|payment_in|payment_out
  product_id INTEGER, qty REAL, unit_price REAL, total REAL, paid REAL, cost REAL DEFAULT 0,
  party_id INTEGER, note TEXT, stock_delta REAL DEFAULT 0, party_delta REAL DEFAULT 0,
  msg_id TEXT, voided INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS pending(user TEXT PRIMARY KEY, payload TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS seen(msg_id TEXT PRIMARY KEY);
"""

class DB:
    def __init__(self, path=None):
        self.c = sqlite3.connect(path or config.DB_PATH, check_same_thread=False)
        self.c.row_factory = sqlite3.Row
        self.c.executescript(SCHEMA)

    # idempotency: WhatsApp may redeliver the same message
    def seen(self, msg_id):
        return bool(msg_id) and self.c.execute("SELECT 1 FROM seen WHERE msg_id=?", (msg_id,)).fetchone() is not None
    def mark(self, msg_id):
        if msg_id:
            self.c.execute("INSERT OR IGNORE INTO seen VALUES(?)", (msg_id,)); self.c.commit()

    # pending clarification state
    def get_pending(self, user):
        r = self.c.execute("SELECT payload,ts FROM pending WHERE user=?", (user,)).fetchone()
        if r and time.time() - r["ts"] < config.PENDING_TTL:
            return json.loads(r["payload"])
        return None
    def set_pending(self, user, p):
        self.c.execute("INSERT OR REPLACE INTO pending VALUES(?,?,?)", (user, json.dumps(p), time.time())); self.c.commit()
    def clear_pending(self, user):
        self.c.execute("DELETE FROM pending WHERE user=?", (user,)); self.c.commit()

    # products
    def product(self, user, name):
        r = self.c.execute("SELECT * FROM products WHERE user=? AND name=?", (user, name)).fetchone()
        if r: return r
        return self.c.execute("SELECT * FROM products WHERE user=? AND name LIKE ?", (user, f"%{name}%")).fetchone()
    def upsert_product(self, user, name, unit=None, stock_add=0, cost=None, price=None):
        p = self.product(user, name)
        if p:
            self.c.execute("UPDATE products SET unit=COALESCE(?,unit), stock=stock+?, cost_price=COALESCE(?,cost_price), sale_price=COALESCE(?,sale_price) WHERE id=?",
                           (unit, stock_add, cost, price, p["id"]))
        else:
            self.c.execute("INSERT INTO products(user,name,unit,stock,cost_price,sale_price) VALUES(?,?,?,?,?,?)",
                           (user, name, unit or "piece", stock_add, cost or 0, price or 0))
        self.c.commit()
        return self.product(user, name)
    def products(self, user):
        return self.c.execute("SELECT * FROM products WHERE user=? ORDER BY name", (user,)).fetchall()

    # parties
    def party(self, user, name, ptype, create=True):
        r = self.c.execute("SELECT * FROM parties WHERE user=? AND name=? AND type=?", (user, name.lower(), ptype)).fetchone()
        if not r and create:
            self.c.execute("INSERT INTO parties(user,name,type) VALUES(?,?,?)", (user, name.lower(), ptype)); self.c.commit()
            r = self.c.execute("SELECT * FROM parties WHERE user=? AND name=? AND type=?", (user, name.lower(), ptype)).fetchone()
        return r
    def parties(self, user, name=None, ptype=None):
        q, a = "SELECT * FROM parties WHERE user=? AND balance<>0", [user]
        if name: q += " AND name LIKE ?"; a.append(f"%{name.lower()}%")
        if ptype: q += " AND type=?"; a.append(ptype)
        return self.c.execute(q + " ORDER BY balance DESC", a).fetchall()

    # transactions (single atomic commit: ledger row + stock + party balance)
    def add_tx(self, user, kind, msg_id, product_id=None, qty=0, price=0, total=0, paid=0,
               party_id=None, note="", stock_delta=0, party_delta=0, cost=0):
        cur = self.c.execute(
            "INSERT INTO tx(user,ts,kind,product_id,qty,unit_price,total,paid,cost,party_id,note,stock_delta,party_delta,msg_id) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (user, time.time(), kind, product_id, qty, price, total, paid, cost, party_id, note, stock_delta, party_delta, msg_id))
        if product_id and stock_delta:
            self.c.execute("UPDATE products SET stock=stock+? WHERE id=?", (stock_delta, product_id))
        if party_id and party_delta:
            self.c.execute("UPDATE parties SET balance=balance+? WHERE id=?", (party_delta, party_id))
        self.c.commit()
        return cur.lastrowid
    def undo_last(self, user):
        t = self.c.execute("SELECT * FROM tx WHERE user=? AND voided=0 ORDER BY id DESC LIMIT 1", (user,)).fetchone()
        if not t: return None
        if t["product_id"] and t["stock_delta"]:
            self.c.execute("UPDATE products SET stock=stock-? WHERE id=?", (t["stock_delta"], t["product_id"]))
        if t["party_id"] and t["party_delta"]:
            self.c.execute("UPDATE parties SET balance=balance-? WHERE id=?", (t["party_delta"], t["party_id"]))
        self.c.execute("UPDATE tx SET voided=1 WHERE id=?", (t["id"],)); self.c.commit()
        return t
    def report(self, user, since):
        def s(kind, col="total"):
            return self.c.execute(f"SELECT COALESCE(SUM({col}),0) v FROM tx WHERE user=? AND kind=? AND voided=0 AND ts>=?", (user, kind, since)).fetchone()["v"]
        sales = s("sale")
        cogs = self.c.execute("SELECT COALESCE(SUM(qty*cost),0) v FROM tx WHERE user=? AND kind='sale' AND voided=0 AND ts>=?", (user, since)).fetchone()["v"]
        return dict(sales=sales, credit=sales - s("sale", "paid"), purchases=s("purchase"), expenses=s("expense"),
                    received=s("payment_in"), paid_out=s("payment_out"), profit=sales - cogs - s("expense"),
                    count=self.c.execute("SELECT COUNT(*) v FROM tx WHERE user=? AND kind='sale' AND voided=0 AND ts>=?", (user, since)).fetchone()["v"])
