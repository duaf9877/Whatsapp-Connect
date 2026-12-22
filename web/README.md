# Shop Console (Assignment 4)

A small Next.js web console for the WhatsApp Business Assistant from Assignment 3. A shop owner signs in, sees customer dues, and sends the assistant a text message.

All shops, customers, phone numbers and CNICs are fictional. Data lives in memory and resets when the server restarts.

## Run
```bash
npm install
cp .env.example .env.local     # then fill in SESSION_SECRET
npm run dev                    # http://localhost:3000
```
Demo sign-in: `bismillah` / `bismillah-demo-1`, or `madina` / `madina-demo-2`.

To use the real Assignment 3 backend, start it with `SIMULATE_API_KEY` set, then set `ASSISTANT_API_URL` and the same value in `ASSISTANT_API_KEY`.

## Deploy to Vercel
1. Import the GitHub repository and set **Root Directory** to `web`.
2. Choose the `assignment-4-security` branch as the production branch (or merge it into `main` first).
3. Add the environment variable `SESSION_SECRET` (32+ random characters).

## Before and after
| Branch | Contents |
|---|---|
| `main` | Baseline with deliberate mistakes. Do not deploy it with real data. |
| `assignment-4-security` | The hardened version |

| Protection | File |
|---|---|
| Content-Security-Policy with nonce | `proxy.ts` |
| Other security headers | `next.config.ts` |
| Signed, HttpOnly session cookie | `lib/session.ts`, `app/login/actions.ts` |
| Authorization and minimal data (DTOs) | `lib/dal.ts` |
| Input validation | `lib/schemas.ts` |
| Origin check, safe error responses | `lib/api.ts` |
| Rate limiting | `lib/rate-limit.ts` |
| Server-only backend key | `lib/assistant.ts` |
