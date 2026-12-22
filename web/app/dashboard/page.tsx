import { redirect } from "next/navigation";
import { logout } from "../login/actions";
import { getShop, listCustomers, listMessages, requireSession } from "@/lib/dal";
import Console from "./Console";
import Customers from "./Customers";

export default async function Dashboard() {
  const session = await requireSession().catch(() => redirect("/login"));
  return (
    <>
      <header>
        <h1 id="shop">{getShop(session).name}</h1>
        <form action={logout}><button>Sign out</button></form>
      </header>
      <main>
        <Customers customers={listCustomers(session)} />
        <Console initial={listMessages(session)} />
      </main>
    </>
  );
}
