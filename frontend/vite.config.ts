import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [
    react(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["favicon.svg", "icons/icon-192.png", "icons/icon-512.png"],
      manifest: {
        name: "EMA OI RADAR",
        short_name: "EMA RADAR",
        description: "Indian market EMA + Volume + OI/PCR scanner",
        theme_color: "#0b1017",
        background_color: "#07090d",
        display: "standalone",
        orientation: "portrait",
        start_url: "/",
        icons: [
          { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any maskable" },
        ],
      },
      workbox: {
        globPatterns: ["**/*.{js,css,html,svg,png,woff2}"],
        runtimeCaching: [
          {
            urlPattern: /\/api\/v1\/status/,
            handler: "NetworkFirst",
            options: { cacheName: "api-status", networkTimeoutSeconds: 3 },
          },
        ],
        navigateFallback: "/index.html",
      },
    }),
  ],
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    allowedHosts: true,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        ws: true,
        configure: (proxy) => {
          proxy.on("error", (_err, _req, res) => {
            const r = res as { writeHead?: Function; end?: Function; headersSent?: boolean };
            if (r && !r.headersSent && r.writeHead && r.end) {
              r.writeHead(503, { "Content-Type": "application/json" });
              r.end(
                JSON.stringify({
                  error:
                    "Backend nahi chal raha (port 8000). Dusri window mein uvicorn start karo, phir F5.",
                }),
              );
            }
          });
        },
      },
      "/health": { target: "http://127.0.0.1:8000", changeOrigin: true },
      "/docs": { target: "http://127.0.0.1:8000", changeOrigin: true },
    },
  },
  preview: {
    host: "0.0.0.0",
    port: 5173,
    allowedHosts: true,
  },
  test: {
    environment: "jsdom",
    globals: true,
  },
});
