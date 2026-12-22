import type { Metadata } from "next";
import { connection } from "next/server";
import "./globals.css";

export const metadata: Metadata = { title: "Shop Console", description: "Web console for the WhatsApp Business Assistant" };

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  await connection(); // render per request, so scripts carry the CSP nonce
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
