"""FastAPI entry point.
  GET/POST /webhook   <- WhatsApp Cloud API
  POST     /simulate  <- local testing without WhatsApp: {"user":"923001234567","text":"..."}
"""
import hmac
import traceback
from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from . import config, nlu, services, speech, whatsapp
from .db import DB

app = FastAPI(title="WhatsApp Business Assistant")
db = DB()

def process(user: str, msg_id: str, text: str):
    """transcript -> Intent -> validate/execute -> reply text. Returns None for duplicate deliveries."""
    if db.seen(msg_id):
        return None
    pending = db.get_pending(user)
    it = nlu.parse(text, pending)
    reply, new_pending, tpl_lang = services.execute(db, user, it, msg_id)
    db.set_pending(user, new_pending) if new_pending else db.clear_pending(user)
    db.mark(msg_id)
    if it.language not in ("ur", "en"):
        reply = nlu.localize(reply, it.language)
    return reply

def handle_whatsapp(msg: dict):
    user, mid = msg["from"], msg["id"]
    if config.ALLOWED and user not in config.ALLOWED:
        return
    try:
        if msg["type"] == "audio":
            if not config.OPENAI_KEY:
                return whatsapp.send_text(user, "Voice is not configured on this server.")
            text = speech.transcribe(whatsapp.download_media(msg["audio"]["id"]))
        elif msg["type"] == "text":
            text = msg["text"]["body"]
        else:
            return
        reply = process(user, mid, text)
        if reply is None:
            return
        whatsapp.send_text(user, reply)                      # written record
        if config.OPENAI_KEY:
            whatsapp.send_audio(user, speech.synthesize(reply))  # spoken reply
    except Exception:
        traceback.print_exc()
        whatsapp.send_text(user, "⚠️ کچھ مسئلہ ہو گیا، براہِ مہربانی دوبارہ بولیں۔ / Something went wrong, please try again.")

@app.get("/webhook")
def verify(mode: str = Query(None, alias="hub.mode"), token: str = Query(None, alias="hub.verify_token"),
           challenge: str = Query(None, alias="hub.challenge")):
    if mode == "subscribe" and token == config.WA_VERIFY:
        return PlainTextResponse(challenge)
    raise HTTPException(403)

@app.post("/webhook")
async def webhook(req: Request, bg: BackgroundTasks):
    body = await req.json()
    for e in body.get("entry", []):
        for c in e.get("changes", []):
            for m in c.get("value", {}).get("messages", []):
                bg.add_task(handle_whatsapp, m)   # reply 200 fast; WhatsApp retries slow webhooks
    return {"ok": True}

@app.post("/simulate")
async def simulate(req: Request):
    if config.SIMULATE_KEY and not hmac.compare_digest(req.headers.get("x-api-key", "").encode(), config.SIMULATE_KEY.encode()):
        raise HTTPException(401)
    b = await req.json()
    return {"reply": process(b["user"], b.get("id", ""), b["text"])}
