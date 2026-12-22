import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Geliştirme sırasında /api istekleri FastAPI'ye (localhost:8000) yönlendirilir.
export default defineConfig({
  plugins: [react()],
  build: { chunkSizeWarningLimit: 1000 },
  server: { proxy: { "/api": "http://localhost:8000" } },
});
