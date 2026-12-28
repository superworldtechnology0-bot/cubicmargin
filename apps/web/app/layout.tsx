import { Geist, JetBrains_Mono } from "next/font/google";
import { Providers } from "@/components/providers";
import "./globals.css";
const sans = Geist({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--geist",
});
const mono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--jet",
});
export const metadata = {
  title: "CubicMargin · Commercial concrete takeoffs & spec risk audits",
  description:
    "Division 03 concrete quantities, Bluebeam-ready plans and a cited risk log with senior civil QA sign-off in 48 hours.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={sans.variable + " " + mono.variable}>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
