import "server-only";
import { cookies } from "next/headers";
import { readSession, SESSION_COOKIE, type Session } from "./session";
import { store, type Customer } from "./store";

// Data access layer: the only module that reads the store for pages and Route Handlers.
// Each function takes a Session, so a caller cannot reach data without passing the check first.

export class HttpError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function requireSession(): Promise<Session> {
  const session = readSession((await cookies()).get(SESSION_COOKIE)?.value);
  if (!session) throw new HttpError(401, "Please sign in.");
  return session;
}

/** The only customer fields the browser may see. Phone and CNIC stay on the server. */
export type CustomerDTO = { id: string; name: string; balance: number };
const toDTO = ({ id, name, balance }: Customer): CustomerDTO => ({ id, name, balance });

export const getShop = (s: Session) => store.shops.find((shop) => shop.id === s.shopId)!;

export const listCustomers = (s: Session) => store.customers.filter((c) => c.shopId === s.shopId).map(toDTO);

export function getCustomer(s: Session, id: string) {
  const customer = store.customers.find((c) => c.id === id);
  if (!customer) throw new HttpError(404, "Customer not found.");
  if (customer.shopId !== s.shopId) throw new HttpError(403, "This customer belongs to another shop.");
  return toDTO(customer);
}

export function addCustomer(s: Session, input: { name: string; phone: string }) {
  const customer: Customer = {
    id: `c${store.customers.length + 1}`, shopId: s.shopId, name: input.name, phone: input.phone, cnic: "", balance: 0,
  };
  store.customers.push(customer);
  return toDTO(customer);
}

export type MessageDTO = { id: number; from: "shop" | "assistant"; text: string };

export const listMessages = (s: Session): MessageDTO[] =>
  store.messages.filter((m) => m.shopId === s.shopId).map(({ id, from, text }) => ({ id, from, text }));

export function addMessage(s: Session, from: MessageDTO["from"], text: string): MessageDTO {
  const id = store.messages.length + 1;
  store.messages.push({ id, shopId: s.shopId, from, text });
  return { id, from, text };
}
