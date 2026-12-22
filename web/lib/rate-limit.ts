import { HttpError } from "./dal";

// Fixed window counter in memory. On Vercel each instance has its own memory, so a
// production deployment should keep the counter in a shared store such as Redis.
const hits = new Map<string, { count: number; resetAt: number }>();

export function rateLimit(key: string, max: number, windowMs = 60_000) {
  const now = Date.now();
  if (hits.size > 10_000) for (const [k, h] of hits) if (h.resetAt <= now) hits.delete(k);
  const hit = hits.get(key);
  if (!hit || hit.resetAt <= now) {
    hits.set(key, { count: 1, resetAt: now + windowMs });
  } else if (++hit.count > max) {
    throw new HttpError(429, "Too many requests. Please wait a minute.");
  }
}
