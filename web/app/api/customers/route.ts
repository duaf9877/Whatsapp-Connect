import { store } from "@/lib/store";

export async function GET() {
  return Response.json(store.customers);
}

export async function POST(req: Request) {
  const body = await req.json();
  const customer = { id: `c${store.customers.length + 1}`, balance: 0, ...body };
  store.customers.push(customer);
  return Response.json(customer, { status: 201 });
}
