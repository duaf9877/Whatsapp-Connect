import { createHmac, timingSafeEqual } from "node:crypto";

export const SESSION_COOKIE = "session";
export const SESSION_SECONDS = 60 * 60 * 8;
export type Session = { shopId: string; exp: number };

function sign(payload: string) {
  const secret = process.env.SESSION_SECRET;
  if (!secret || secret.length < 32) throw new Error("SESSION_SECRET must be set (32+ characters)");
  return createHmac("sha256", secret).update(payload).digest();
}

export function createSession(shopId: string) {
  const session: Session = { shopId, exp: Date.now() + SESSION_SECONDS * 1000 };
  const payload = Buffer.from(JSON.stringify(session)).toString("base64url");
  return `${payload}.${sign(payload).toString("base64url")}`;
}

/** Returns the session, or null if the token is missing, altered or expired. */
export function readSession(token: string | undefined): Session | null {
  const [payload, signature] = token?.split(".") ?? [];
  if (!payload || !signature) return null;
  const given = Buffer.from(signature, "base64url");
  const expected = sign(payload);
  if (given.length !== expected.length || !timingSafeEqual(given, expected)) return null;
  const session: Session = JSON.parse(Buffer.from(payload, "base64url").toString());
  return session.exp > Date.now() ? session : null;
}
