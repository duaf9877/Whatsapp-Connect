import { askAssistant } from "@/lib/assistant";
import { store } from "@/lib/store";

export async function POST(req: Request) {
  if (req.headers.get("x-api-key") !== process.env.NEXT_PUBLIC_ASSISTANT_KEY) {
    return Response.json({ error: "Bad key" }, { status: 401 });
  }
  const { shopId, text } = await req.json();
  const shop = store.shops.find((s) => s.id === shopId)!;
  const reply = await askAssistant(shop.whatsapp, text);
  const id = store.messages.length + 1;
  const messages = [
    { id, shopId, from: "shop" as const, text },
    { id: id + 1, shopId, from: "assistant" as const, text: reply },
  ];
  store.messages.push(...messages);
  return Response.json({ messages });
}
