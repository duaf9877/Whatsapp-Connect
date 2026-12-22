"""Understanding layer: spoken text (any Pakistani language) -> structured Intent.

Two parsers share one interface:
  * LLM parser (Claude with forced tool-use => guaranteed JSON schema)
  * Offline demo parser (regex, Roman-Urdu/English) so the project runs & tests without API keys
The LLM only EXTRACTS. All validation, arithmetic and database writes are deterministic (services.py).
"""
import json, re
from typing import Optional
import httpx
from pydantic import BaseModel
from . import config

INTENTS = ["add_product", "record_sale", "record_purchase", "record_expense", "payment_received",
           "payment_made", "check_stock", "check_balance", "report", "undo", "unclear"]

class Intent(BaseModel):
    intent: str = "unclear"
    language: str = "ur"          # ur, pa, ps, sd, skr, bal, hi, en
    product: Optional[str] = None  # canonical lowercase English name, e.g. "sugar"
    quantity: Optional[float] = None
    unit: Optional[str] = None     # kg, litre, piece, dozen, bag, packet ...
    unit_price: Optional[float] = None
    total_amount: Optional[float] = None
    paid_amount: Optional[float] = None
    payment_type: Optional[str] = None  # cash | credit
    party: Optional[str] = None         # customer / supplier name
    category: Optional[str] = None      # expense category: rent, electricity, salary ...
    period: Optional[str] = None        # today | week | month
    asked: Optional[str] = None         # field we asked the user about (filled by services)

SYSTEM = """You are the language-understanding module of a voice bookkeeping assistant for Pakistani shopkeepers.
The input is a transcript of a voice message in Urdu, Pashto, Punjabi, Sindhi, Saraiki, Balochi, Hindi or English
(often Roman script or code-mixed). Extract ONE business instruction by calling record_intent.
Rules:
- Never guess. If a value was not said, leave it null. Missing values will be asked from the user later.
- product: canonical lowercase English name (cheeni/chini/چینی -> sugar, atta -> flour, chawal -> rice, doodh -> milk, cheeni, ghee, daal -> lentils, chai patti -> tea).
- Convert spoken numbers to digits (do sau = 200, dhai = 2.5, dedh = 1.5, sawa sau = 125, paune do = 1.75). "Lakh" = 100000, "hazaar" = 1000.
- unit_price = price per ONE unit ("180 rupay kilo"). total_amount = whole-bill amount ("kul 1800").
- payment_type = credit when words like udhaar/udhar/baqi/khata/credit are used, else cash if said, else null.
- payment_received = a customer paid back money; payment_made = shopkeeper paid a supplier.
- check_balance = how much a customer owes / we owe a supplier (omit party to ask for all).
- report = daily/weekly/monthly summary of sales, expenses, profit. period defaults to today.
- undo = cancel/delete the last entry ("ghalat ho gaya", "wapis kar do").
- language = the language the user SPOKE (ISO-like code above).
- If PENDING is provided, the message is probably the answer to the question we asked: fill the missing field and keep the other fields. If it is clearly a new unrelated instruction, ignore PENDING.
- If not a business instruction, intent = unclear."""

TOOL = {
    "name": "record_intent",
    "description": "Return the structured business instruction.",
    "input_schema": {"type": "object", "required": ["intent", "language"], "properties": {
        "intent": {"type": "string", "enum": INTENTS},
        "language": {"type": "string"},
        "product": {"type": ["string", "null"]}, "quantity": {"type": ["number", "null"]},
        "unit": {"type": ["string", "null"]}, "unit_price": {"type": ["number", "null"]},
        "total_amount": {"type": ["number", "null"]}, "paid_amount": {"type": ["number", "null"]},
        "payment_type": {"type": ["string", "null"], "enum": ["cash", "credit", None]},
        "party": {"type": ["string", "null"]}, "category": {"type": ["string", "null"]},
        "period": {"type": ["string", "null"], "enum": ["today", "week", "month", None]}}},
}

def llm_parse(text: str, pending: Optional[dict]) -> Intent:
    user = f"TRANSCRIPT: {text}" + (f"\nPENDING: {json.dumps(pending, ensure_ascii=False)}" if pending else "")
    r = httpx.post("https://api.anthropic.com/v1/messages", timeout=40,
        headers={"x-api-key": config.ANTHROPIC_KEY, "anthropic-version": "2023-06-01"},
        json={"model": config.LLM_MODEL, "max_tokens": 600, "system": SYSTEM,
              "tools": [TOOL], "tool_choice": {"type": "tool", "name": "record_intent"},
              "messages": [{"role": "user", "content": user}]})
    r.raise_for_status()
    for b in r.json()["content"]:
        if b["type"] == "tool_use":
            d = {k: v for k, v in b["input"].items() if k in Intent.model_fields}
            return Intent(**d)
    return Intent()

def localize(text: str, lang: str) -> str:
    """Re-word a finished reply in the user's own language. Numbers must not change."""
    if lang in ("ur", "en") or not config.ANTHROPIC_KEY:
        return text
    try:
        r = httpx.post("https://api.anthropic.com/v1/messages", timeout=30,
            headers={"x-api-key": config.ANTHROPIC_KEY, "anthropic-version": "2023-06-01"},
            json={"model": config.LLM_MODEL, "max_tokens": 400,
                  "system": "Translate the shop-assistant message into the requested language, in the script commonly used for it in Pakistan. Keep every number, emoji and name exactly. Output only the translation.",
                  "messages": [{"role": "user", "content": f"Language code: {lang}\n\n{text}"}]})
        r.raise_for_status()
        return r.json()["content"][0]["text"].strip()
    except Exception:
        return text

# ---------------- offline demo parser (Roman Urdu / English) ----------------
ALIAS = {"cheeni": "sugar", "chini": "sugar", "sugar": "sugar", "chawal": "rice", "rice": "rice",
         "atta": "flour", "flour": "flour", "ghee": "ghee", "doodh": "milk", "milk": "milk",
         "daal": "lentils", "dal": "lentils", "tel": "oil", "oil": "oil", "namak": "salt", "salt": "salt"}
UNITS = {"kilo": "kg", "kg": "kg", "litre": "litre", "liter": "litre", "dozen": "dozen", "darjan": "dozen",
         "bori": "bag", "bag": "bag", "packet": "packet", "piece": "piece"}
PRICE_W = ("rupay", "rupee", "rupees", "rs", "ka", "kay")
PERIODS = {"aaj": "today", "today": "today", "hafta": "week", "week": "week", "mahina": "month", "month": "month"}

def mock_parse(text: str, pending: Optional[dict]) -> Intent:
    t = text.lower()
    toks = re.findall(r"[a-z]+|\d+(?:\.\d+)?", t)
    nums = [float(x) for x in toks if re.fullmatch(r"\d+(?:\.\d+)?", x)]
    if pending and pending.get("asked"):
        p = Intent(**pending); a = p.asked
        if a in ("quantity", "unit_price", "amount") and nums:
            setattr(p, "total_amount" if a == "amount" else a, nums[0]); p.asked = None; return p
        if a == "product" and any(w in ALIAS for w in toks):
            p.product = next(ALIAS[w] for w in toks if w in ALIAS); p.asked = None; return p
        if a == "party" and toks:
            p.party = " ".join(toks); p.asked = None; return p
    it = Intent(language="en" if re.search(r"\b(sold|bought|stock|how much|report)\b", t) else "ur")
    it.product = next((ALIAS[w] for w in toks if w in ALIAS), None)
    for i, w in enumerate(toks):
        if re.fullmatch(r"\d+(?:\.\d+)?", w) and i + 1 < len(toks):
            nxt = toks[i + 1]
            if nxt in UNITS and it.quantity is None: it.quantity, it.unit = float(w), UNITS[nxt]
            elif nxt in PRICE_W and it.unit_price is None: it.unit_price = float(w)
    if any(w in toks for w in ("udhaar", "udhar", "credit", "baqi")): it.payment_type = "credit"
    m = re.search(r"(?:to|ko|from)\s+([a-z]+)", t) or re.search(r"([a-z]+)\s+(?:ko|se)\b", t)
    if m and m.group(1) not in ALIAS and m.group(1) not in ("aaj", "kal"): it.party = m.group(1)
    if any(w in t for w in ("undo", "ghalat", "wapis")): it.intent = "undo"
    elif any(w in t for w in ("report", "hisaab kitab", "bikri kitni", "kitni bikri", "profit")):
        it.intent = "report"; it.period = next((PERIODS[w] for w in toks if w in PERIODS), "today")
    elif any(w in t for w in ("bechi", "becha", "bech", "sold", "sale")): it.intent = "record_sale"
    elif any(w in t for w in ("khareedi", "kharidi", "khareeda", "kharida", "bought", "purchase")): it.intent = "record_purchase"
    elif "kharcha" in t or "expense" in t:
        it.intent = "record_expense"; it.total_amount = nums[0] if nums else None; it.category = "general"
    elif any(w in t for w in ("wasool", "received")): it.intent, it.total_amount = "payment_received", (nums[0] if nums else None)
    elif any(w in t for w in ("stock", "kitni", "kitna", "bachi")) and "baqi" not in t: it.intent = "check_stock"
    elif any(w in t for w in ("baqi", "dues", "owes")): it.intent = "check_balance"
    elif any(w in t for w in ("naya", "add")): it.intent = "add_product"
    return it

def parse(text: str, pending: Optional[dict] = None) -> Intent:
    if config.ANTHROPIC_KEY:
        try:
            return llm_parse(text, pending)
        except Exception as e:  # network / API failure -> safe fallback, never crash
            print("LLM parse failed:", e)
    return mock_parse(text, pending)
