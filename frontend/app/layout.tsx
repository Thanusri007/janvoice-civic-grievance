import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "JanVoice — Your Voice, Your Grievance",
  description:
    "Voice-first multilingual civic grievance filing assistant (100% local, zero paid APIs).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
