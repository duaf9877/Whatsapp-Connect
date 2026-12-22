import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "Shop Console", description: "Web console for the WhatsApp Business Assistant" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
