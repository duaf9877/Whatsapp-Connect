import "server-only";

// Talks to the Assignment 3 FastAPI backend. Without ASSISTANT_API_URL a small demo reply is used,
// so the console can be deployed on its own.
export async function askAssistant(whatsapp: string, text: string): Promise<string> {
  const url = process.env.ASSISTANT_API_URL;
  if (!url) return demoReply(text);
  const res = await fetch(`${url}/simulate`, {
    method: "POST",
    headers: { "content-type": "application/json", "x-api-key": process.env.ASSISTANT_API_KEY ?? "" },
    body: JSON.stringify({ user: whatsapp, text }),
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`assistant backend returned ${res.status}`);
  return (await res.json()).reply ?? "";
}

function demoReply(text: string) {
  const sale = text.match(/(\d+)\s*(?:kilo|kg)\s+(\w+)\s+(\d+)\s*(?:rupay|rs)/i);
  if (!sale) return "Sorry, I didn't understand.\nExample: 10 kilo cheeni 180 rupay kilo bechi";
  const [, qty, product, price] = sale;
  return `Sale recorded: ${qty} kg ${product} x ${price} = PKR ${(+qty * +price).toLocaleString("en")}.`;
}
