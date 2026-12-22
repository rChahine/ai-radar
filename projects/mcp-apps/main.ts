import { fileURLToPath } from "node:url";
import { createMcpExpressApp } from "@modelcontextprotocol/express";
import { NodeStreamableHTTPServerTransport } from "@modelcontextprotocol/node";
import { StdioServerTransport } from "@modelcontextprotocol/server/stdio";
import { creerServeur } from "./server.ts";

export function creerAppHttp() {
  // Sans option, seules les connexions depuis cet ordinateur sont acceptées.
  const app = createMcpExpressApp();

  app.all("/mcp", async (req, res) => {
    const server = creerServeur();
    const transport = new NodeStreamableHTTPServerTransport({ sessionIdGenerator: undefined });
    res.on("close", () => { void transport.close(); void server.close(); });
    try {
      await server.connect(transport);
      await transport.handleRequest(req, res, req.body);
    } catch (erreur) {
      console.error(erreur);
      if (!res.headersSent) {
        res.status(500).json({ jsonrpc: "2.0", error: { code: -32603, message: "Erreur interne" }, id: null });
      }
    }
  });

  // Page de démonstration : un mini-assistant sans IA, pour voir l'interface.
  app.get("/", (_req, res) => res.sendFile(fileURLToPath(new URL("./dist/demo/index.html", import.meta.url))));
  return app;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  if (process.argv.includes("--stdio")) {
    await creerServeur().connect(new StdioServerTransport());
  } else {
    const port = Number(process.env.PORT ?? 3001);
    creerAppHttp().listen(port, "127.0.0.1", () => {
      console.log(`Démonstration : http://localhost:${port}/\nServeur MCP   : http://localhost:${port}/mcp`);
    });
  }
}
