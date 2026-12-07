import { resolve } from "node:path";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [tailwindcss()],
  build: {
    rollupOptions: {
      // Duas páginas: a home (recomendação) e o cadastro de peças.
      input: {
        main: resolve(import.meta.dirname, "index.html"),
        cadastro: resolve(import.meta.dirname, "cadastro.html"),
      },
    },
  },
});
