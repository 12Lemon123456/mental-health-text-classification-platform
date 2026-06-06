import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // 固定端口，避免与常见 5173/3000/8080 等冲突；若占用可改此处
  server: {
    port: 5188,
    strictPort: true,
    host: "127.0.0.1",
    // 将 /api 代理到 FastAPI（psych_exp_api），实现前后端联调
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
