import assert from "node:assert/strict";
import type { AddressInfo } from "node:net";
import { after, before, test } from "node:test";
import { Client, StreamableHTTPClientTransport } from "@modelcontextprotocol/client";
import { getToolUiResourceUri, isToolVisibilityAppOnly, RESOURCE_MIME_TYPE } from "@modelcontextprotocol/ext-apps/app-bridge";
import { creerAppHttp } from "../main.ts";
import { URI_INTERFACE } from "../server.ts";
import { calculer } from "../src/calcul.ts";

const entree = { tache: "Trier les factures", minutes: 15, foisParSemaine: 10, heuresMiseEnPlace: 6 };
const client = new Client({ name: "test", version: "1.0.0" });
let http: ReturnType<ReturnType<typeof creerAppHttp>["listen"]>;

before(async () => {
  http = creerAppHttp().listen(0, "127.0.0.1");
  await new Promise((ok) => http.once("listening", ok));
  const { port } = http.address() as AddressInfo;
  await client.connect(new StreamableHTTPClientTransport(new URL(`http://127.0.0.1:${port}/mcp`)));
});
after(async () => { await client.close(); http.close(); http.closeAllConnections(); });

test("le calcul est juste", () => {
  // 15 min x 10 = 2,5 h/semaine : 130 h/an, 10,8 h/mois, 6 h amorties en 2,4 semaines
  const r = calculer(entree);
  assert.equal(r.heuresParMois, 10.8);
  assert.equal(r.semainesPourRentabiliser, 2.4);
  assert.equal(r.heuresNettesPremiereAnnee, 124);
});

test("les outils sont reliés à l'interface", async () => {
  const { tools } = await client.listTools();
  const outil = (nom: string) => tools.find((t) => t.name === nom)!;
  assert.equal(getToolUiResourceUri(outil("estimer-automatisation")), URI_INTERFACE);
  assert.equal(isToolVisibilityAppOnly(outil("estimer-automatisation")), false);
  assert.equal(isToolVisibilityAppOnly(outil("recalculer")), true);
});

test("l'interface est livrée en un seul fichier HTML", async () => {
  const page = (await client.readResource({ uri: URI_INTERFACE })).contents[0]!;
  assert.equal(page.mimeType, RESOURCE_MIME_TYPE);
  assert.ok("text" in page);
  assert.match(page.text, /Calculateur d'automatisation/);
  assert.doesNotMatch(page.text, /<script[^>]+src=/);
});

test("l'outil renvoie du texte et des données", async () => {
  const r = await client.callTool({ name: "estimer-automatisation", arguments: entree });
  assert.deepEqual(r.structuredContent, calculer(entree));
  assert.equal(r.content[0]?.type, "text");
});

test("une entrée invalide est refusée", async () => {
  const r = await client.callTool({ name: "recalculer", arguments: { ...entree, minutes: -5 } });
  assert.equal(r.isError, true);
});
