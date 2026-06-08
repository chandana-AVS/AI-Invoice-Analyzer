import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Load env from the project root (one level up) so a single shared .env
  // serves both frontend and backend. Vite still only exposes VITE_* vars.
  // Relative to this config's directory (frontend/).
  envDir: "..",
  server: {
    port: 5173,
  },
});
