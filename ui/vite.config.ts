import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.indexOf("node_modules") === -1) {
            return undefined;
          }

          if (id.indexOf("recharts") !== -1) {
            return "recharts-vendor";
          }

          if (id.indexOf("node_modules\\d3-") !== -1 || id.indexOf("node_modules/d3-") !== -1) {
            return "d3-vendor";
          }
          return undefined;
        },
      },
    },
  },
  server: {
    host: "127.0.0.1",
    port: 5173,
  },
});
