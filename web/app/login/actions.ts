"use server";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { verifyPassword } from "@/lib/password";
import { rateLimit } from "@/lib/rate-limit";
import { createSession, SESSION_COOKIE, SESSION_SECONDS } from "@/lib/session";
import { store } from "@/lib/store";

export async function login(_prev: string, form: FormData): Promise<string> {
  const username = String(form.get("username"));
  const user = store.users.find((u) => u.username === username);
  try {
    // Unknown names share one counter, so random names cannot fill the memory.
    rateLimit(`login:${user ? username : "unknown"}`, 10);
  } catch {
    return "Too many attempts. Please wait a minute.";
  }
  if (!user || !verifyPassword(String(form.get("password")), user.passwordHash)) return "Wrong username or password.";
  (await cookies()).set(SESSION_COOKIE, createSession(user.shopId), {
    httpOnly: true, secure: true, sameSite: "lax", path: "/", maxAge: SESSION_SECONDS,
  });
  redirect("/dashboard");
}

export async function logout() {
  (await cookies()).delete(SESSION_COOKIE);
  redirect("/login");
}
