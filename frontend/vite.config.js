import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Inject a fallback Content-Security-Policy meta tag into the PRODUCTION build
// only (SR-09). In prod Nginx sends the authoritative CSP header; this meta is
// a defense-in-depth fallback for any deployment that bypasses Nginx. It is NOT
// added in dev, where a strict script-src would break Vite's HMR.
function cspFallback() {
  const csp =
    "default-src 'self'; " +
    "img-src 'self' data: https://*.tile.openstreetmap.org; " +
    "style-src 'self' 'unsafe-inline'; " +
    "script-src 'self'; " +
    "object-src 'none'; base-uri 'self'; form-action 'self'";
  return {
    name: "csp-fallback-meta",
    apply: "build",
    transformIndexHtml(html) {
      return html.replace(
        "</title>",
        `</title>\n    <meta http-equiv="Content-Security-Policy" content="${csp}" />`,
      );
    },
  };
}

// Vite config. In dev, /api is proxied to the FastAPI backend so the SPA and
// API share an origin (mirrors how Nginx routes in production).
export default defineConfig({
  plugins: [react(), cspFallback()],
  server: {
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: "./src/test/setup.js",
  },
});
