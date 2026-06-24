import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Vite config. In dev, /api is proxied to the FastAPI backend so the SPA and
// API share an origin (mirrors how Nginx routes in production).
export default defineConfig({
  plugins: [react()],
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
