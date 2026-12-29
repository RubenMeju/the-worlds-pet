import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// AUD-05: Vite lee el .env de la RAÍZ del repo (donde vive VITE_API_URL de
// desarrollo), no uno inexistente en apps/web. En producción, la variable
// real del entorno (build arg VITE_API_URL="") tiene prioridad porque las
// variables del proceso ganan a los ficheros .env.
export default defineConfig({
  plugins: [react()],
  envDir: "../..",
});
