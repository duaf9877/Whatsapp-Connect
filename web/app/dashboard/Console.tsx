"use client";
import { useState } from "react";
import type { MessageDTO } from "@/lib/dal";

export default function Console({ initial }: { initial: MessageDTO[] }) {
  const [messages, setMessages] = useState(initial);
  const [text, setText] = useState("");
  const [error, setError] = useState("");

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch("/api/message", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const data = await res.json();
    if (!res.ok) return setError(data.error);
    setError("");
    setText("");
    setMessages((m) => [...m, ...data.messages]);
  }

  return (
    <section>
      <h2>Messages</h2>
      <div className="log">
        {messages.map((m) => (
          <div key={m.id} className={`msg ${m.from}`}>{m.text}</div>
        ))}
      </div>
      <form onSubmit={send}>
        <input aria-label="Message" placeholder="10 kilo cheeni 180 rupay kilo bechi" value={text} onChange={(e) => setText(e.target.value)} />
        <button>Send</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  );
}
