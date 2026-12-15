const backendOrigin = process.env.API_INTERNAL_URL || "http://localhost:8000";

const nextConfig = {
  async rewrites() {
    return [
      { source: "/api-docs", destination: `${backendOrigin}/docs` },
      { source: "/openapi.json", destination: `${backendOrigin}/openapi.json` },
      { source: "/api/:path*", destination: `${backendOrigin}/api/:path*` },
    ];
  },
};

export default nextConfig;
