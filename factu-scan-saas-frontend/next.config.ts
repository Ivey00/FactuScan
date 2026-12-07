import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  async rewrites() {
    const internal = process.env.INTERNAL_API_URL?.replace(/\/$/, "");
    if (!internal) return [];
    return [
      { source: "/api/v1/:path*", destination: `${internal}/api/v1/:path*` },
      ...["/ready", "/health", "/docs", "/redoc", "/openapi.json"].map(path => ({ source: path, destination: `${internal}${path}` })),
    ];
  },
  experimental: { proxyClientMaxBodySize: "25mb" },
  /* config options here */
  // This entry URL has no UI to prerender or validate as an instant segment.
  async redirects() {
    return [{ source: "/", destination: "/dashboard", permanent: false }];
  },
  cacheComponents: true,
  partialPrefetching: true,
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
