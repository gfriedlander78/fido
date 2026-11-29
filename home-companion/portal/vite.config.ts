import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// `npm run dev` proxies the API to a daemon on :8080 (run it with FIDO_SIMULATE=1
// on a laptop). `npm run build` writes dist/, which web_server.py serves.
const daemon = process.env.FIDO_DAEMON ?? "http://localhost:8080";

export default defineConfig({
  plugins: [react()],
  build: { target: "safari15" },
  server: {
    host: true,
    proxy: {
      "/api": daemon,
      "/ws": { target: daemon.replace(/^http/, "ws"), ws: true },
    },
  },
});
