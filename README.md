# AI-Powered WhatsApp Business Assistant (Assignment 03)

Speak to a WhatsApp number in Urdu/Pashto/Punjabi/Sindhi/Saraiki/Balochi/Hindi → the backend transcribes, understands, records sales/purchases/expenses/credit, updates stock, and replies with a **voice note + text**.
Full design: [`docs/DESIGN.md`](docs/DESIGN.md)

## 1. Run locally (no API keys needed)
```bash
pip install -r requirements.txt
pytest -q                                   # 6 tests
uvicorn app.main:app --reload
curl -X POST localhost:8000/simulate -H 'content-type: application/json' \
  -d '{"user":"923001234567","text":"Aaj 10 kilo cheeni 180 rupay kilo ke hisaab se bechi hai"}'
```
Without keys the offline demo parser handles Roman-Urdu/English phrases.

## 2. Full version (real voice + WhatsApp)
1. Copy `.env.example` → `.env`, fill keys: `ANTHROPIC_API_KEY` (understanding), `OPENAI_API_KEY` (speech-to-text + voice reply).
2. Meta for Developers → create app → add **WhatsApp** product → copy temporary token and Phone-number ID into `.env`.
3. `set -a; source .env; set +a; uvicorn app.main:app --port 8000` then `ngrok http 8000`.
4. In Meta console → WhatsApp → Configuration: Callback URL `https://<ngrok>/webhook`, Verify token = `WHATSAPP_VERIFY_TOKEN`, subscribe to **messages**.
5. Add your phone as a test recipient and send a voice note to the test number.

## Structure
```
app/main.py       webhook + /simulate, pipeline orchestration
app/nlu.py        LLM intent extraction (+ offline parser)
app/services.py   validation, clarification, accounting & stock logic
app/db.py         SQLite schema and atomic ledger operations
app/speech.py     STT / TTS     app/whatsapp.py  Cloud API client
app/i18n.py       Urdu/English reply templates
tests/            pytest suite
```

## Web console (Assignment 4)
`web/` holds a Next.js console for this backend and its security hardening. See [`web/README.md`](web/README.md).
