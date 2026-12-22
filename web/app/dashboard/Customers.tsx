"use client";
import { useState } from "react";
import type { Customer } from "@/lib/store";

export default function Customers({ customers }: { customers: Customer[] }) {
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
