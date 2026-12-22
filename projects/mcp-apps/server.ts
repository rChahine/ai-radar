import fs from "node:fs/promises";
import { McpServer } from "@modelcontextprotocol/server";
import { registerAppResource, registerAppTool, RESOURCE_MIME_TYPE } from "@modelcontextprotocol/ext-apps/server";
import { calculer, Entree, Resultat, resumer } from "./src/calcul.ts";

// C'est cette adresse qui relie l'outil à son interface.
export const URI_INTERFACE = "ui://automatisation/calculateur.html";
const FICHIER = new URL("./dist/mcp-app.html", import.meta.url);

const repondre = (entree: Entree) => {
  const r = calculer(entree);
  return {
    content: [{ type: "text" as const, text: resumer(r) }], // pour le modèle, et les clients sans interface
    structuredContent: r, // pour l'interface
  };
};

export function creerServeur() {
  const server = new McpServer({ name: "mcp-apps", version: "1.0.0" });

  // 1. L'outil que l'assistant appelle. Son résultat s'affiche dans l'interface.
  registerAppTool(server, "estimer-automatisation", {
    title: "Estimer une automatisation",
    description: "Estime le temps gagné en automatisant une tâche répétitive et affiche un calculateur interactif.",
    inputSchema: Entree,
    outputSchema: Resultat,
    annotations: { readOnlyHint: true },
    _meta: { ui: { resourceUri: URI_INTERFACE } },
  }, async (entree) => repondre(entree));

  // 2. Un outil réservé à l'interface : l'assistant ne le voit pas.
  registerAppTool(server, "recalculer", {
    title: "Recalculer",
    description: "Recalcule l'estimation quand un curseur bouge.",
    inputSchema: Entree,
    outputSchema: Resultat,
    annotations: { readOnlyHint: true },
    _meta: { ui: { resourceUri: URI_INTERFACE, visibility: ["app"] } },
  }, async (entree) => repondre(entree));

  // 3. L'interface elle-même : une page HTML autonome.
  registerAppResource(server, "Calculateur d'automatisation", URI_INTERFACE, {}, async () => ({
    contents: [{ uri: URI_INTERFACE, mimeType: RESOURCE_MIME_TYPE, text: await fs.readFile(FICHIER, "utf-8") }],
  }));

  return server;
}
