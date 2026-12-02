import type { NextConfig } from "next";

const config: NextConfig = {
  output: "standalone",
  devIndicators: false,
  experimental: { cpus: 2 },
  async rewrites() {
    const origin = process.env.CELLSCOPE_API_ORIGIN ?? "http://127.0.0.1:8100";
    return [{ source: "/api/cellscope/:path*", destination: `${origin}/:path*` }];
  },
};
export default config;
