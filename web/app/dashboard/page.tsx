import { cookies } from "next/headers";
import { logout } from "../login/actions";
import { store } from "@/lib/store";
import Console from "./Console";
import Customers from "./Customers";

export default async function Dashboard() {
  const shopId = (await cookies()).get("shop")?.value;
  const shop = store.shops.find((s) => s.id === shopId)!;
  return (
    <>
      <header>
        <h1 id="shop">{shop.name}</h1>
        <form action={logout}><button>Sign out</button></form>
      </header>
      <main>
        <Customers customers={store.customers.filter((c) => c.shopId === shopId)} />
        <Console shopId={shop.id} initial={store.messages.filter((m) => m.shopId === shopId)} />
      </main>
    </>
  );
}
