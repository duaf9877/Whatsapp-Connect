"use client";
import { useState } from "react";
import type { CustomerDTO } from "@/lib/dal";

export default function Customers({ customers }: { customers: CustomerDTO[] }) {
  const [filter, setFilter] = useState("");
  const rows = customers.filter((c) => c.name.toLowerCase().includes(filter.toLowerCase()));
  return (
    <section>
      <h2>Customer dues</h2>
      <input aria-label="Filter customers" placeholder="Filter by name" value={filter} onChange={(e) => setFilter(e.target.value)} />
      <table>
        <thead><tr><th>Customer</th><th>Owes (PKR)</th></tr></thead>
        <tbody>{rows.map((c) => <tr key={c.id}><td>{c.name}</td><td>{c.balance.toLocaleString("en")}</td></tr>)}</tbody>
      </table>
    </section>
  );
}
