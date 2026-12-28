import type { NextConfig } from "next";
const backend = process.env.CM_API_URL || "http://127.0.0.1:8123";
const config: NextConfig = {
  env: {
    NEXT_PUBLIC_CM_DEMO:
      process.env.VERCEL &&
      !process.env.CM_API_URL &&
      process.env.CM_DEMO !== "0"
        ? "1"
        : "0",
  },
  devIndicators: false,
  poweredByHeader: false,
  experimental: { cpus: 2, proxyClientMaxBodySize: "105mb" },
  async rewrites() {
    if (process.env.VERCEL && !process.env.CM_API_URL) return [];
    return [{ source: "/service/:path*", destination: backend + "/:path*" }];
  },
};
export default config;
