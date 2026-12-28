import type { NextConfig } from "next";
const live = process.env.APP_ENV === "production";
if (
  live &&
  (!process.env.CM_API_URL?.startsWith("https://") ||
    process.env.CM_DEMO === "1")
)
  throw new Error("Production needs HTTPS CM_API_URL and demo disabled");
const backend = process.env.CM_API_URL || "http://127.0.0.1:8123";
const config: NextConfig = {
  output: process.env.CM_STANDALONE === "1" ? "standalone" : undefined,
  env: {
    NEXT_PUBLIC_CM_DEMO:
      process.env.VERCEL &&
      !process.env.CM_API_URL &&
      process.env.CM_DEMO !== "0"
        ? "1"
        : "0",
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Permissions-Policy",
            value: "camera=(), microphone=(), geolocation=()",
          },
          {
            key: "Content-Security-Policy",
            value:
              "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
          },
        ],
      },
    ];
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
