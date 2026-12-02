import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// In development the React app runs on :5173 and the API on :8000.
// The proxy forwards API calls to FastAPI, so the browser sees one origin
// and the backend needs no CORS settings.
const api = "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      "/kpis": api,
      "/late-orders": api,
      "/health": api,
      "/ask": api,
      "/heatmap": api,
      "/playbook": api,
    },
  },
});
