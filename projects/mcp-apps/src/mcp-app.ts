import { App, applyDocumentTheme, applyHostStyleVariables, type McpUiHostContext } from "@modelcontextprotocol/ext-apps";
import { resumer, type Entree, type Resultat } from "./calcul.ts";

const $ = <T extends HTMLElement>(s: string) => document.querySelector<T>(s)!;
const curseurs = [...document.querySelectorAll<HTMLInputElement>("input[type=range]")];
const bouton = $<HTMLButtonElement>("button");
const etat = $("#etat");
const nombre = (n: number) => n.toLocaleString("fr-FR");

let courant: Resultat | undefined;
let numero = 0;
let minuterie: ReturnType<typeof setTimeout>;

const app = new App({ name: "Calculateur d'automatisation", version: "1.0.0" });

function libelles() {
  for (const c of curseurs) c.parentElement!.querySelector("output")!.textContent = `${nombre(+c.value)} ${c.dataset.unite}`;
}

function afficher(r: Resultat) {
  courant = r;
  $("#tache").textContent = r.tache;
  $("#mois").textContent = `${nombre(r.heuresParMois)} h`;
  $("#rentable").textContent = `${nombre(r.semainesPourRentabiliser)} sem.`;
  $("#annee").textContent = `${nombre(r.heuresNettesPremiereAnnee)} h`;
  for (const c of curseurs) {
    c.value = String(r[c.name as keyof Resultat]);
    c.disabled = false;
  }
  bouton.disabled = false;
  libelles();
}

function theme(ctx?: Partial<McpUiHostContext>) {
  if (ctx?.theme) applyDocumentTheme(ctx.theme);
  if (ctx?.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
}

// L'interface rappelle un outil du serveur, sans passer par le modèle.
async function recalculer() {
  if (!courant) return;
  const moi = ++numero;
  const valeurs = Object.fromEntries(curseurs.map((c) => [c.name, +c.value]));
  const entree = { tache: courant.tache, ...valeurs } as Entree;
  try {
    const r = await app.callServerTool({ name: "recalculer", arguments: entree });
    if (moi !== numero) return; // une demande plus récente est en cours
    if (r.isError || !r.structuredContent) throw new Error("Le serveur a refusé le calcul.");
    afficher(r.structuredContent as Resultat);
    etat.textContent = "";
  } catch (e) {
    if (moi === numero) etat.textContent = `Calcul impossible : ${(e as Error).message}`;
  }
}

$("#reglages").addEventListener("input", () => {
  numero++; // rend caduque toute réponse encore en route
  bouton.disabled = true;
  libelles();
  clearTimeout(minuterie);
  minuterie = setTimeout(recalculer, 150);
});

// Un simple bouton : l'envoi de <form> est bloqué dans le cadre isolé d'un hôte.
bouton.addEventListener("click", async () => {
  if (!courant) return;
  try {
    const r = await app.sendMessage({ role: "user", content: [{ type: "text", text: resumer(courant) }] });
    etat.textContent = r.isError ? "L'assistant a refusé le message." : "Envoyé à l'assistant.";
  } catch (e) {
    etat.textContent = `Envoi impossible : ${(e as Error).message}`;
  }
});

// À définir avant connect(), pour ne pas manquer le premier résultat.
app.ontoolresult = (r) => {
  if (r.isError || !r.structuredContent) etat.textContent = "L'outil n'a pas renvoyé d'estimation.";
  else afficher(r.structuredContent as Resultat);
};
app.onhostcontextchanged = theme;

try {
  await app.connect();
  theme(app.getHostContext());
} catch (e) {
  etat.textContent = `Connexion impossible : ${(e as Error).message}`;
}
