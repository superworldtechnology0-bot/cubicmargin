import type { Metadata } from "next";
import Link from "next/link";
import { Workspace } from "@/components/workspace";
import { Header } from "@/components/header";
import "./globals.css";
export const metadata: Metadata = {
  title: {
    default: "CubicMargin — Shipping profit calculator",
    template: "%s · CubicMargin",
  },
  description:
    "Estimate dimensional weight, compare shipping costs and calculate profit per order. Save packaging options and find the sale price for your target margin.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="flex min-h-screen flex-col">
        <a href="#content" className="sr-only focus:not-sr-only focus:p-3">
          Skip to content
        </a>
        <Workspace>
          <Header />
          <main id="content" className="grow">
            {children}
          </main>
        </Workspace>
        <footer className="border-t bg-white py-7">
          <div className="wrap flex flex-wrap items-center justify-between gap-4 text-sm text-muted-foreground">
            <span>© 2026 CubicMargin</span>
            <div className="flex gap-5">
              <Link href="/#faq">FAQ</Link>
              <Link href="/privacy">Privacy</Link>
              <Link href="/calculator">Calculator</Link>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
