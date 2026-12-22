"use client";
import { useState } from "react";
import type { Message } from "@/lib/store";

export default function Console({ shopId, initial }: { shopId: string; initial: Message[] }) {
  const [messages, setMessages] = useState(initial);
  const [text, setText] = useState("");
  const [error, setError] = useState("");

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const res = await fetch("/api/message", {
      method: "POST",
      headers: { "content-type": "application/json", "x-api-key": process.env.NEXT_PUBLIC_ASSISTANT_KEY! },
      body: JSON.stringify({ shopId, text }),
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
          <div key={m.id} className={`msg ${m.from}`}
            dangerouslySetInnerHTML={{ __html: m.text.replace(/\n/g, "<br>") }} />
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
