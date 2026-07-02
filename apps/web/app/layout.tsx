import type { Metadata } from "next";
import { Geist } from "next/font/google";
import { HeaderSwitcher } from "@/components/layout/HeaderSwitcher";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Cutterlab — Vos dessins. Vos outils.",
  description:
    "Transformez un dessin ou une photo en outil personnalisé, prêt à être fabriqué.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr" className={`${geistSans.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col bg-background text-foreground">
        <HeaderSwitcher />
        <main className="flex flex-1 flex-col">{children}</main>
      </body>
    </html>
  );
}
