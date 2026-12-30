import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

// AUD-05: Vite lee el .env de la RAÍZ del repo (VITE_API_URL de desarrollo),
// no uno inexistente en apps/web. En producción, la variable real del
// entorno (build arg VITE_API_URL="") tiene prioridad porque las variables
// del proceso ganan a los ficheros .env.
//
// Dev same-origin: el frontend va a http://localhost:5173 y llama a la API
// con rutas relativas ("/api/...", "/health"); este proxy las reenvía a
// Django en 127.0.0.1:8001. Así las cookies de sesión/CSRF (SameSite=Lax)
// se guardan y se envían dentro del mismo sitio. Sin proxy, localhost→
// 127.0.0.1 es cross-site y el login falla con 403 CSRF. Sobreescribible con
// VITE_PROXY_TARGET (p. ej. otro puerto de API).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, "../..", "VITE_");
  const apiTarget = env.VITE_PROXY_TARGET ?? "http://127.0.0.1:8001";
  return {
    plugins: [react()],
    envDir: "../..",
    server: {
      proxy: {
        "/api": { target: apiTarget, changeOrigin: true },
        "/health": { target: apiTarget, changeOrigin: true },
      },
    },
  };
});
