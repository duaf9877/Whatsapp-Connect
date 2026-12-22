import { handle, parseBody, requireSameOrigin } from "@/lib/api";
import { addCustomer, listCustomers, requireSession } from "@/lib/dal";
import { newCustomer } from "@/lib/schemas";

export const GET = () => handle(async () => Response.json(listCustomers(await requireSession())));

export const POST = (req: Request) =>
  handle(async () => {
    requireSameOrigin(req);
    const session = await requireSession();
    const input = await parseBody(req, newCustomer);
    return Response.json(addCustomer(session, input), { status: 201 });
  });
