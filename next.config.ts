import type { NextConfig } from "next";
// Only expose the public project identifiers when web sign-in is configured.
const projectId =
  process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID ||
  process.env.FIREBASE_PROJECT_ID;
const config: NextConfig = {
  env:
    projectId && process.env.NEXT_PUBLIC_FIREBASE_API_KEY
      ? {
          NEXT_PUBLIC_FIREBASE_PROJECT_ID: projectId,
          NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN:
            process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN ||
            projectId + ".firebaseapp.com",
        }
      : {},
  poweredByHeader: false,
  devIndicators: false,
  experimental: { cpus: 2 },
  serverExternalPackages: ["cloudinary", "sharp"],
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "DENY" },
          {
            key: "Permissions-Policy",
            value: "camera=(), microphone=(), geolocation=()",
          },
        ],
      },
    ];
  },
};
export default config;
