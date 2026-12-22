import { handle, parseBody, requireSameOrigin } from "@/lib/api";
import { askAssistant } from "@/lib/assistant";
import { addMessage, getShop, requireSession } from "@/lib/dal";
import { rateLimit } from "@/lib/rate-limit";
import { newMessage } from "@/lib/schemas";

export const POST = (req: Request) =>
  handle(async () => {
    requireSameOrigin(req);
    const session = await requireSession();
    rateLimit(`message:${session.shopId}`, 20);
    const { text } = await parseBody(req, newMessage);
    const reply = await askAssistant(getShop(session).whatsapp, text);
    return Response.json({ messages: [addMessage(session, "shop", text), addMessage(session, "assistant", reply)] });
  });
