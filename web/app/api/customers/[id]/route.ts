import { store } from "@/lib/store";

export async function GET(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const customer = store.customers.find((c) => c.id === id);
  if (!customer) return Response.json({ error: "Not found" }, { status: 404 });
  return Response.json(customer);
}
