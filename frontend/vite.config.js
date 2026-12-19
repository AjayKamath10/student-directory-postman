import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  preview: { port: 5173, strictPort: true },
  server: {
    port: 5173,
    // Fail instead of silently moving to 5174: the backend only allows CORS from 5173.
    strictPort: true,
  },
});
