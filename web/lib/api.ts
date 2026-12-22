import type { z } from "zod";
import { HttpError } from "./dal";

/** Runs a Route Handler and turns every failure into a short JSON error without internals. */
export async function handle(fn: () => Promise<Response>): Promise<Response> {
  try {
    return await fn();
  } catch (e) {
    if (e instanceof HttpError) return Response.json({ error: e.message }, { status: e.status });
    console.error(e); // details go to the server log only
    return Response.json({ error: "Something went wrong." }, { status: 500 });
  }
}

/** Browsers send Origin on every cross-site POST, so a different host means a forged request. */
export function requireSameOrigin(req: Request) {
  const origin = req.headers.get("origin");
  if (origin && (!URL.canParse(origin) || new URL(origin).host !== req.headers.get("host"))) {
    throw new HttpError(403, "Cross-site request refused.");
  }
}

export async function parseBody<T extends z.ZodType>(req: Request, schema: T): Promise<z.infer<T>> {
  const result = schema.safeParse(await req.json().catch(() => undefined));
  if (result.success) return result.data;
  const issue = result.error.issues[0];
  throw new HttpError(400, `Invalid input: ${[issue.path.join("."), issue.message].filter(Boolean).join(": ")}`);
}
