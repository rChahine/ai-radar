import { defineConfig } from "vite";
import { viteSingleFile } from "vite-plugin-singlefile";

const input = process.env.INPUT;
if (!input) throw new Error("La variable INPUT est requise (voir package.json)");

// Chaque page est regroupée en un seul fichier HTML : une MCP App est
// livrée à l'assistant comme un texte unique, sans fichiers à côté.
export default defineConfig({
  plugins: [viteSingleFile()],
  build: { outDir: "dist", emptyOutDir: false, rollupOptions: { input } },
});
