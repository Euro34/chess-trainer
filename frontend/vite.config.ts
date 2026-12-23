/// <reference types="vitest/config" />
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In the dev container the API is another service; locally it may run on the host.
const apiTarget = process.env.API_PROXY_TARGET ?? "http://localhost:8000";
// Docker Desktop normally forwards file events; set VITE_USE_POLLING=true only if it does not.
const usePolling = process.env.VITE_USE_POLLING === "true";

export default defineConfig({
	plugins: [react()],
	server: {
		host: "0.0.0.0",
		port: 5173,
		strictPort: true,
		proxy: { "/api": { target: apiTarget, changeOrigin: true } },
		watch: { usePolling },
	},
	test: {
		environment: "jsdom",
		globals: true,
		setupFiles: ["./src/test/setup.ts"],
		css: false,
	},
});
