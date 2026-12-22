# Assignment 03 – System Design: AI-Powered WhatsApp Business Assistant

## 1. Problem summary
A shopkeeper with limited literacy must run daily bookkeeping **only by sending WhatsApp voice notes**, in Urdu, Pashto, Punjabi, Sindhi, Saraiki, Balochi or Hindi. The system must understand, record, update stock, answer questions, reply (ideally by voice), and **ask instead of guessing** when details are missing.

## 2. Requirements
| # | Requirement | How we meet it |
|---|---|---|
| F1 | WhatsApp is the only UI | WhatsApp Cloud API webhook; no app/dashboard |
| F2 | Voice in many languages, conversational | Multilingual STT + LLM extraction (no fixed commands) |
| F3 | Inventory: add product, check stock, update qty | `add_product`, `check_stock`, stock deltas on every transaction |
| F4 | Sales & purchases adjust inventory | `record_sale` / `record_purchase` write ledger + stock atomically |
| F5 | Accounts: income, expenses, credit, dues, supplier payments | Ledger `tx` table + `parties` balances; `payment_received/made` |
| F6 | Spoken queries/reports | `check_stock`, `check_balance`, `report` (today/week/month) |
| F7 | Voice reply | Deterministic text reply -> TTS -> WhatsApp voice note (+ text copy) |
| F8 | Clarify when unclear | Validation layer asks one question and remembers the half-finished entry |
| NF | Accuracy, safety, low latency, privacy | See sections 6–8 |

## 3. Architecture
```
 Shopkeeper (WhatsApp voice note)
        │
        ▼
 WhatsApp Cloud API ──webhook──► FastAPI  /webhook  (returns 200 immediately, work runs in background)
                                     │
        ┌────────────────────────────┤
        ▼                            ▼
 1. Download audio            Idempotency check (message id)
 2. Speech-to-Text (Whisper, auto language detect)
        ▼
 3. NLU – LLM with forced JSON tool-call  → Intent{intent, product, qty, unit, price, party, ...}
        ▼   (pending clarification from DB is passed in as context)
 4. Business Service (deterministic Python)
        • validates required fields  ──missing──► ask ONE question, save pending state
        • normalises units, computes totals (qty × price)
        • writes ledger + stock + party balance in ONE SQLite transaction
        ▼
 5. Reply builder (templates; numbers come from code, never from the LLM)
        • non-Urdu/English users: LLM only re-words the finished text
        ▼
 6. Text-to-Speech → WhatsApp voice note  (+ written text for the record)
```
**Key design decision – "LLM extracts, code decides."** The LLM never does arithmetic or writes to the database. It only turns speech into a structured intent. Everything that touches money or stock is deterministic and testable, which prevents hallucinated transactions.

## 4. Data model (SQLite → PostgreSQL in production)
- `products(user, name, unit, stock, cost_price, sale_price)`
- `parties(user, name, type[customer|supplier], balance)` – customer balance = they owe us; supplier balance = we owe them
- `tx(kind, product_id, qty, unit_price, total, paid, cost, party_id, stock_delta, party_delta, msg_id, voided)` – append-only ledger; each row stores the deltas it applied, so **undo** is an exact reversal and history is never deleted
- `pending(user, payload, ts)` – half-finished entry awaiting an answer (expires in 10 min)
- `seen(msg_id)` – de-duplicates WhatsApp redeliveries
All rows are scoped by the shopkeeper's phone number → multi-tenant by design.

## 5. Conversation flows
**Complete instruction** – *"Aaj 10 kilo cheeni 180 rupay kilo ke hisaab se bechi hai."*
STT → `record_sale{product:sugar, qty:10, unit:kg, unit_price:180}` → total 1,800 → stock −10 → reply "Sale recorded: 10 kg sugar × 180 = 1,800 PKR. Stock left: 40 kg." (voice + text)

**Missing detail** – *"Cheeni bechi 200 rupay kilo."* → qty missing → bot asks "How much sugar?" (nothing recorded) → user: *"Paanch kilo"* → LLM is given the pending entry, fills `quantity=5` → record 1,000 PKR.

**Credit sale** – *"Ahmed ko 2 kilo cheeni 180 ki udhaar di"* → customer Ahmed balance +360. Later *"Ahmed se 200 wasool hue"* → balance 160.

**Other**: "cheeni kitni bachi hai", "kis ka kitna udhaar baqi hai", "aaj ki report", "ghalat ho gaya, wapis kar do" (undo).

## 6. Language strategy
- **Whisper-class STT** officially covers Urdu, Hindi, Punjabi, Pashto and Sindhi. **Saraiki and Balochi** have little ASR data: they are transcribed best-effort (usually close to Urdu/Punjabi/Sindhi text) and the LLM, which sees code-mixed text, extracts meaning from it. Because a wrong guess is dangerous, the **clarification step is the safety net**: low-confidence/incomplete instructions are never saved.
- Production improvement: fine-tune/adapt STT on shopkeeper vocabulary (product names, numbers like *dhai, sawa, dedh*), or add Google Chirp / Meta MMS as a fallback engine for Pashto/Sindhi/Balochi. The `speech.py` module is the only file to change.
- The LLM prompt includes a Pakistani trade glossary (cheeni→sugar, atta→flour) and spoken-number rules (*dhai = 2.5, sawa sau = 125*).
- Replies use the user's detected language (Urdu and English templates built-in; other languages are re-worded by the LLM while numbers are copied unchanged).

## 7. Reliability, accuracy & safety
- **Clarify-don't-guess**: required fields per intent are validated in code (sale needs product, qty, price; credit needs a customer name).
- **Atomic writes** (ledger + stock + balance in one commit) and **idempotent webhook** (same message id processed once).
- **Undo** for the last entry; ledger is append-only (audit trail).
- **Fast ACK** to WhatsApp, processing in a background task; errors produce a friendly voice/text apology instead of silence.
- **Fallbacks**: if the LLM API fails, the offline parser handles basic Roman-Urdu/English commands.
- Negative stock is allowed with a warning (shopkeepers often forget to enter purchases) rather than blocking a real sale.
- Suggested extension: read-back confirmation for high-value entries (> PKR 100,000).

## 8. Security & privacy
Webhook verify-token; optional allow-list of phone numbers; HTTPS only; secrets via environment variables; data isolated per phone number; voice audio is transcribed and **not stored**; recommend X-Hub-Signature-256 verification and encryption at rest in production.

## 9. Technology choices (not prescribed – justified)
| Layer | Choice | Why / alternatives |
|---|---|---|
| Channel | WhatsApp Cloud API (Meta) | Free tier, official, supports voice notes. Alt: Twilio |
| Backend | Python + FastAPI | Fast to build, async webhooks |
| STT | OpenAI Whisper | Broad South-Asian language coverage. Alt: Google Chirp, local faster-whisper |
| NLU | Claude (tool-use JSON) | Handles code-mixed speech & numbers; schema-guaranteed output |
| TTS | OpenAI TTS (Opus) | Output is WhatsApp-voice-note compatible. Alt: Google/Azure Urdu voices |
| DB | SQLite → PostgreSQL | Zero setup for demo; ACID transactions |
| Deploy | Docker on any VPS / Railway / Render, HTTPS tunnel (ngrok) for demo | |

## 10. Testing
`tests/test_flow.py` (pytest) covers: the assignment's sugar scenario (PKR 1,800), stock changes, clarification, credit + repayment, undo, duplicate-message protection, daily report. Run: `pytest -q`.
Manual acceptance: record 10 voice notes per language with varied phrasing and measure (a) transcription accuracy (b) correct-intent rate (c) % of ambiguous inputs that triggered a question instead of a wrong record.

## 11. Limitations & future work
Saraiki/Balochi accuracy; one business per phone number; no GST/tax; profit is an estimate (uses last purchase price as cost); add multi-staff access, low-stock alerts, daily voice summary at closing time, photo of ledger (OCR), and fine-tuned local ASR.

## 12. Suggested demo script (5 minutes)
1. "Cheeni 50 kilo 150 rupay kilo khareedi" → purchase, stock 50
2. "Aaj 10 kilo cheeni 180 rupay kilo bechi" → 1,800 sale, stock 40
3. "Cheeni bechi 200 rupay kilo" → bot asks quantity; answer "paanch kilo"
4. "Ahmed ko 2 kilo cheeni udhaar di" → credit; "Ahmed ka kitna baqi hai"
5. "Kharcha 300 rupay bijli" → expense; "Aaj ki report" → totals; "Ghalat ho gaya" → undo
