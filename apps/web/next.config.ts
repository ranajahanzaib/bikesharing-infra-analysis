import type { NextConfig } from "next";

const apiOrigin = new URL(
  process.env.VELOATLAS_API_ORIGIN ?? "http://127.0.0.1:8080",
);

if (apiOrigin.protocol !== "http:" && apiOrigin.protocol !== "https:") {
  throw new Error("VELOATLAS_API_ORIGIN must use HTTP or HTTPS");
}

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${apiOrigin.origin}/api/:path*`,
      },
    ];
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
