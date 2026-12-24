import type { NextConfig } from "next";

// This file cannot import from src/, so it reads the address settings itself.
// Every other file gets its settings from src/lib/config.ts.
const isProduction = process.env.NODE_ENV === "production";
const apiUrl = new URL(process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000");
const aiApiUrl = new URL(process.env.NEXT_PUBLIC_AI_API_URL ?? "http://localhost:8001");

/**
 * The Content Security Policy. Next.js needs inline scripts, so 'unsafe-inline' stays
 * (see "Known gaps" in CLAUDE.md). Everything else is limited to this site and the two APIs.
 */
function contentSecurityPolicy(): string {
  const devScripts = isProduction ? "" : " 'unsafe-eval'";
  const devConnect = isProduction ? "" : " ws://localhost:*";
  return [
    "default-src 'self'",
    `script-src 'self' 'unsafe-inline'${devScripts}`,
    "style-src 'self' 'unsafe-inline'",
    `img-src 'self' data: blob: ${apiUrl.origin}`,
    `connect-src 'self' ${apiUrl.origin} ${aiApiUrl.origin}${devConnect}`,
    "font-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

const securityHeaders = [
  { key: "Content-Security-Policy", value: contentSecurityPolicy() },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
  ...(isProduction ? [{ key: "Strict-Transport-Security", value: "max-age=31536000" }] : []),
];

const apiIsLocal = ["localhost", "127.0.0.1", "[::1]"].includes(apiUrl.hostname);

const nextConfig: NextConfig = {
  // A small self-contained server for the Docker image (see the Dockerfile).
  output: "standalone",
  // Development only: other addresses that may open the dev server (such as the virtual network
  // address of WSL or Hyper-V, 172.x.x.x). Without this, live reload is blocked for them.
  // Does not apply to a production build.
  allowedDevOrigins: ["172.*.*.*", "192.168.*.*", "10.*.*.*"],
  cacheComponents: true,
  partialPrefetching: true,
  poweredByHeader: false,
  images: {
    // Product images are only allowed from the API's media address.
    remotePatterns: [
      {
        protocol: apiUrl.protocol.replace(":", "") as "http" | "https",
        hostname: apiUrl.hostname,
        port: apiUrl.port,
        pathname: "/media/products/**",
      },
    ],
    // Next.js 16 refuses images from local addresses. Needed on this computer: in development,
    // and when the API itself is on localhost (such as a production build tried locally).
    // A real production API has a public host name, so it never gets this exception.
    dangerouslyAllowLocalIP: !isProduction || apiIsLocal,
  },
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
};

export default nextConfig;
