"""WhatsApp Cloud API helpers."""
import httpx
from . import config

G = "https://graph.facebook.com/v20.0"
H = lambda: {"Authorization": f"Bearer {config.WA_TOKEN}"}

def download_media(media_id: str) -> bytes:
    meta = httpx.get(f"{G}/{media_id}", headers=H(), timeout=30).json()
    return httpx.get(meta["url"], headers=H(), timeout=60).content

def send_text(to: str, body: str):
    httpx.post(f"{G}/{config.WA_PHONE_ID}/messages", headers=H(), timeout=30,
               json={"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": body}})

def send_audio(to: str, audio: bytes):
    up = httpx.post(f"{G}/{config.WA_PHONE_ID}/media", headers=H(), timeout=60,
                    data={"messaging_product": "whatsapp", "type": "audio/ogg"},
                    files={"file": ("reply.ogg", audio, "audio/ogg")}).json()
    httpx.post(f"{G}/{config.WA_PHONE_ID}/messages", headers=H(), timeout=30,
               json={"messaging_product": "whatsapp", "to": to, "type": "audio", "audio": {"id": up["id"]}})
