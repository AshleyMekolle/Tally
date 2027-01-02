import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The browser only talks to Vite. Vite passes every /api request on to FastAPI.
// Set TALLY_API_URL to use a backend on another address.
const backend = process.env.TALLY_API_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": backend } },
});
