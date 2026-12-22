import os

def env(k, d=""):
    return os.getenv(k, d)

DB_PATH = env("DB_PATH", "shop.db")
WA_TOKEN = env("WHATSAPP_TOKEN")
WA_PHONE_ID = env("WHATSAPP_PHONE_ID")
WA_VERIFY = env("WHATSAPP_VERIFY_TOKEN", "verify-me")
ANTHROPIC_KEY = env("ANTHROPIC_API_KEY")
LLM_MODEL = env("LLM_MODEL", "claude-sonnet-5-5")
OPENAI_KEY = env("OPENAI_API_KEY")
ALLOWED = [x.strip() for x in env("ALLOWED_NUMBERS").split(",") if x.strip()]
SIMULATE_KEY = env("SIMULATE_API_KEY")  # when set, /simulate requires it in x-api-key
TZ = "Asia/Karachi"
PENDING_TTL = 600  # seconds a clarification question stays open
