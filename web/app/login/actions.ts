"use server";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { verifyPassword } from "@/lib/password";
import { store } from "@/lib/store";

export async function login(_prev: string, form: FormData): Promise<string> {
  const user = store.users.find((u) => u.username === form.get("username"));
  if (!user || !verifyPassword(String(form.get("password")), user.passwordHash)) return "Wrong username or password.";
  (await cookies()).set("shop", user.shopId);
  redirect("/dashboard");
}

export async function logout() {
  (await cookies()).delete("shop");
  redirect("/login");
}
