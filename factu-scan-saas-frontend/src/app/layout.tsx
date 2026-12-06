import type { Metadata } from "next";
import { DM_Sans, Plus_Jakarta_Sans } from "next/font/google";
import { Providers } from "@/lib/providers";
import { appearanceBootstrap } from "@/lib/appearance";
import "./globals.css";
import "@/styles/tokens.css";
import "@/styles/motion.css";

const dmSans = DM_Sans({
  variable: "--font-dm-sans",
  subsets: ["latin"],
});

const jakarta = Plus_Jakarta_Sans({
  variable: "--font-jakarta",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "FactuScan — Votre espace comptable",
  description: "Votre espace de traitement et de validation des factures.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="fr"
      suppressHydrationWarning
      data-mode="light"
      data-accent="blue"
      className={`${dmSans.variable} ${jakarta.variable} h-full antialiased`}
    >
      <head><script dangerouslySetInnerHTML={{ __html: appearanceBootstrap }} /></head>
      <body className="min-h-full flex flex-col"><Providers>{children}</Providers></body>
    </html>
  );
}
