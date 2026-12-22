// Un hôte minimal, pour essayer l'app sans assistant ni clé d'API.
// Ce n'est pas un modèle de sécurité : un vrai hôte isole l'interface plus strictement.
import { Client, StreamableHTTPClientTransport } from "@modelcontextprotocol/client";
import { AppBridge, getToolUiResourceUri, PostMessageTransport } from "@modelcontextprotocol/ext-apps/app-bridge";

const journal = document.querySelector("#journal")!;
const noter = (texte: string) => {
  const li = document.createElement("li");
  li.textContent = texte;
  journal.append(li);
};

try {
  const client = new Client({ name: "hote-demo", version: "1.0.0" });
  await client.connect(new StreamableHTTPClientTransport(new URL("/mcp", location.href)));

  const { tools } = await client.listTools();
  const outil = tools.find((t) => t.name === "estimer-automatisation")!;
  const uri = getToolUiResourceUri(outil)!;
  noter(`outil trouvé : ${outil.name} → ${uri}`);

  const page = (await client.readResource({ uri })).contents[0]!;
  if (!("text" in page)) throw new Error("Interface illisible");

  const iframe = document.querySelector("iframe")!;
  const args = { tache: "Trier les factures reçues par e-mail", minutes: 15, foisParSemaine: 10, heuresMiseEnPlace: 6 };

  const pont = new AppBridge(null, { name: "hote-demo", version: "1.0.0" }, { serverTools: {}, message: { text: {} } },
    { hostContext: { theme: "light" } });
  pont.oncalltool = async (params) => {
    noter(`l'interface appelle : ${params.name}`);
    return client.callTool(params);
  };
  pont.onmessage = async ({ content }) => {
    noter(`message pour l'assistant : ${content.map((c) => (c.type === "text" ? c.text : "")).join(" ")}`);
    return {};
  };
  pont.onsizechange = ({ height }) => { if (height) iframe.style.height = `${height + 2}px`; };
  pont.oninitialized = async () => {
    await pont.sendToolInput({ arguments: args });
    const resultat = await client.callTool({ name: outil.name, arguments: args });
    await pont.sendToolResult(resultat);
    noter("résultat de l'outil transmis à l'interface");
  };

  // Le pont écoute avant que l'interface ne démarre.
  await pont.connect(new PostMessageTransport(iframe.contentWindow!, iframe.contentWindow!));
  iframe.srcdoc = page.text;
} catch (e) {
  noter(`erreur : ${(e as Error).message}`);
}
