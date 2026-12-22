import { handle } from "@/lib/api";
import { getCustomer, requireSession } from "@/lib/dal";

export const GET = (_req: Request, { params }: { params: Promise<{ id: string }> }) =>
  handle(async () => Response.json(getCustomer(await requireSession(), (await params).id)));
