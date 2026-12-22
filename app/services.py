"""Business logic. Deterministic: validates the Intent, asks for missing details, writes records, builds the reply."""
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from . import config
from .db import DB
from .i18n import M
from .nlu import Intent

def n(x):
    x = float(x or 0)
    return f"{x:,.0f}" if abs(x - round(x)) < 1e-9 else f"{x:,.2f}"

def since(period):
    now = datetime.now(ZoneInfo(config.TZ))
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    days = {"week": 6, "month": 29}.get(period or "today", 0)
    return start.timestamp() - days * 86400

def to_base_unit(q, unit):
    if unit in ("g", "gram", "grams") and q is not None:
        return q / 1000, "kg"
    return q, unit

def execute(db: DB, user: str, it: Intent, msg_id: str):
    """Returns (reply_text, pending_dict_or_None, template_language)."""
    lang = it.language if it.language in M else "ur"
    T = M[lang]
    it.quantity, it.unit = to_base_unit(it.quantity, it.unit)

    def ask(field, **kw):
        it.asked = field
        return T["need_" + field].format(product=it.product or "", **kw), it.model_dump(), lang

    k = it.intent
    if k == "unclear":
        return T["unclear"], None, lang
    if k == "undo":
        t = db.undo_last(user)
        return (T["undo_ok"].format(kind=t["kind"], total=n(t["total"])) if t else T["undo_none"]), None, lang

    if k in ("record_sale", "record_purchase"):
        if not it.product: return ask("product")
        if not it.quantity: return ask("quantity")
        prod = db.product(user, it.product)
        price = it.unit_price
        if price is None and it.total_amount: price = it.total_amount / it.quantity
        if price is None and k == "record_sale" and prod and prod["sale_price"]: price = prod["sale_price"]
        if price is None and k == "record_purchase" and prod and prod["cost_price"]: price = prod["cost_price"]
        if price is None: return ask("unit_price")
        total = it.total_amount or it.quantity * price
        credit = it.payment_type == "credit"
        if credit and not it.party: return ask("party")
        paid = 0 if credit and it.paid_amount is None else (it.paid_amount if it.paid_amount is not None else total)
        unit = it.unit or (prod["unit"] if prod else "piece")
        prod = prod or db.upsert_product(user, it.product, unit=unit)
        ptype = "customer" if k == "record_sale" else "supplier"
        party = db.party(user, it.party, ptype) if it.party else None
        due = total - paid if party else 0
        sign = -1 if k == "record_sale" else 1
        if k == "record_sale":
            db.upsert_product(user, prod["name"], price=price)
        else:
            db.upsert_product(user, prod["name"], cost=price)
        db.add_tx(user, "sale" if k == "record_sale" else "purchase", msg_id, prod["id"], it.quantity, price, total, paid,
                  party["id"] if party else None, stock_delta=sign * it.quantity, party_delta=due,
                  cost=prod["cost_price"] if k == "record_sale" else 0)
        stock = db.product(user, prod["name"])["stock"]
        name = it.product
        if k == "record_sale":
            cr = T["credit"].format(party=it.party, due=n(due)) if due > 0 else ""
            text = T["sale_ok"].format(qty=n(it.quantity), unit=unit, product=name, price=n(price), total=n(total), credit=cr, stock=n(stock))
            if stock < 0: text += T["low_stock"]
        else:
            text = T["purchase_ok"].format(qty=n(it.quantity), unit=unit, product=name, price=n(price), total=n(total), stock=n(stock))
        return text, None, lang

    if k == "record_expense":
        amt = it.total_amount or it.unit_price
        if not amt: return ask("amount")
        db.add_tx(user, "expense", msg_id, total=amt, paid=amt, note=it.category or "general")
        return T["expense_ok"].format(amount=n(amt), category=it.category or "general"), None, lang

    if k in ("payment_received", "payment_made"):
        if not it.party: return ask("party")
        amt = it.total_amount or it.paid_amount
        if not amt: return ask("amount")
        inc = k == "payment_received"
        party = db.party(user, it.party, "customer" if inc else "supplier")
        db.add_tx(user, "payment_in" if inc else "payment_out", msg_id, total=amt, paid=amt, party_id=party["id"], party_delta=-amt)
        bal = db.c.execute("SELECT balance FROM parties WHERE id=?", (party["id"],)).fetchone()["balance"]
        return T["pay_in_ok" if inc else "pay_out_ok"].format(party=it.party, amount=n(amt), balance=n(bal)), None, lang

    if k == "add_product":
        if not it.product: return ask("product")
        p = db.upsert_product(user, it.product, unit=it.unit, stock_add=it.quantity or 0, price=it.unit_price)
        return T["added"].format(product=it.product, stock=n(p["stock"]), unit=p["unit"]), None, lang

    if k == "check_stock":
        if it.product:
            p = db.product(user, it.product)
            return (T["stock_one"].format(product=it.product, stock=n(p["stock"]), unit=p["unit"]) if p
                    else T["stock_none"].format(product=it.product)), None, lang
        ps = db.products(user)
        if not ps: return T["stock_empty"], None, lang
        return T["stock_list"].format(lines="\n".join(f"• {p['name']}: {n(p['stock'])} {p['unit']}" for p in ps)), None, lang

    if k == "check_balance":
        rows = db.parties(user, it.party)
        if not rows: return T["bal_none"], None, lang
        if it.party and len(rows) == 1:
            r = rows[0]
            return T["bal_one"].format(party=r["name"], balance=n(r["balance"]), kind=T["k_" + r["type"]]), None, lang
        lines = "\n".join(f"• {r['name']}: {n(r['balance'])} ({T['k_' + r['type']]})" for r in rows)
        return T["bal_all"].format(lines=lines), None, lang

    if k == "report":
        r = db.report(user, since(it.period))
        return T["report"].format(period=T["p_" + (it.period or "today")], sales=n(r["sales"]), count=r["count"], credit=n(r["credit"]),
                                  purchases=n(r["purchases"]), expenses=n(r["expenses"]), received=n(r["received"]), profit=n(r["profit"])), None, lang

    return T["unclear"], None, lang
