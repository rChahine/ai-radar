# mcp-apps

Un exemple minimal de **MCP Apps** : un outil pour assistant IA qui affiche une interface interactive au lieu de répondre seulement par du texte.

L'exemple estime le temps gagné en automatisant une tâche répétitive. L'assistant fournit une première estimation, puis vous ajustez les curseurs directement dans la conversation.

## Le concept

**MCP** (Model Context Protocol) est un protocole client-serveur fondé sur JSON-RPC 2.0. Un **serveur** expose des outils (`tools`) et des ressources (`resources`) ; un **hôte** (Claude, VS Code…) s'y connecte et les met à disposition du modèle.

Sans extension, le résultat d'un outil est surtout du texte, des images ou du JSON. Dès qu'il faut comparer, filtrer ou régler quelque chose, chaque ajustement coûte un aller-retour complet : message de l'utilisateur, raisonnement du modèle, nouvel appel d'outil.

**MCP Apps** (`io.modelcontextprotocol/ui`, SEP-1865) est l'extension officielle qui permet à un serveur de livrer aussi une **interface**. Elle repose sur trois idées :

1. **L'interface est une ressource MCP.** C'est un document HTML5 servi à une adresse `ui://…`, avec le type MIME `text/html;profile=mcp-app`.
2. **L'outil la désigne à l'avance**, dans ses métadonnées (`_meta.ui.resourceUri`). L'hôte peut donc la précharger, la mettre en cache et l'inspecter avant tout appel.
3. **L'interface parle le même protocole.** Affichée dans une iframe isolée, elle échange avec l'hôte des messages JSON-RPC par `postMessage`. Elle ne contacte jamais directement le serveur MCP.

### Pourquoi une ressource déclarée, et pas du HTML dans le résultat ?

Le gabarit (HTML, stable) est séparé des données (résultat de l'outil, variable). Le premier se met en cache et se contrôle une fois ; les secondes seules circulent à chaque appel. Un outil qui renverrait du HTML imposerait de tout retransmettre et de tout revérifier à chaque fois.

### Les trois acteurs

```mermaid
flowchart LR
  M[Modèle] <--> H[Hôte]
  H <-->|"MCP : HTTP ou stdio"| S[Serveur MCP]
  H <-->|"JSON-RPC par postMessage"| V["Vue (iframe isolée)"]
```

L'hôte est le point de passage obligé. Du point de vue de la vue, il se comporte comme un serveur MCP ; du point de vue du serveur, il reste un client ordinaire. C'est ce qui lui permet de filtrer, de journaliser ou de soumettre chaque appel à une autorisation.

## Essayer en 2 minutes, sans clé d'API

Il faut [Node.js](https://nodejs.org) 20 ou plus récent.

Depuis la racine du dépôt `ai-radar` :

```bash
npm install
npx nx demo mcp-apps
```

Ouvrez ensuite http://localhost:3001. Déplacez un curseur, puis cliquez sur « Envoyer à l'assistant » : la liste sous l'interface montre les échanges. Cette page imite un assistant, aucune IA n'est appelée.

## L'utiliser dans Claude Desktop

1. À la racine du dépôt, lancez `npm install`, puis `npx nx build mcp-apps`.
2. Ajoutez ceci au fichier `claude_desktop_config.json`, en remplaçant les deux `/CHEMIN/VERS` :

```json
{
  "mcpServers": {
    "mcp-apps": {
      "command": "node",
      "args": [
        "/CHEMIN/VERS/ai-radar/node_modules/tsx/dist/cli.mjs",
        "/CHEMIN/VERS/ai-radar/projects/mcp-apps/main.ts",
        "--stdio"
      ]
    }
  }
}
```

3. Redémarrez Claude Desktop et demandez par exemple : « Estime l'automatisation du tri de mes factures : 15 minutes, 10 fois par semaine, 6 heures de mise en place. »

## Comment ça marche

### 1. Déclaration de l'outil

`registerAppTool` (dans `server.ts`) ajoute les métadonnées à l'outil. Voici un extrait de la réponse réelle à `tools/list` :

```json
{
  "name": "estimer-automatisation",
  "annotations": { "readOnlyHint": true },
  "_meta": {
    "ui": { "resourceUri": "ui://automatisation/calculateur.html" },
    "ui/resourceUri": "ui://automatisation/calculateur.html"
  }
}
```

La seconde clé est l'ancienne notation, ajoutée par le SDK pour les hôtes plus anciens.

### 2. Visibilité : qui a le droit d'appeler quoi

`_meta.ui.visibility` vaut `["model", "app"]` par défaut. Ce projet utilise les deux cas :

| Outil | `visibility` | Le modèle le voit | La vue peut l'appeler |
| --- | --- | --- | --- |
| `estimer-automatisation` | par défaut | oui | oui |
| `recalculer` | `["app"]` | non | oui |

`recalculer` sert aux curseurs. Le masquer évite d'encombrer le contexte du modèle avec un outil qui ne lui sert à rien. C'est l'hôte qui applique cette règle, pas le serveur : **ce n'est pas un contrôle d'accès**. Un client MCP quelconque peut toujours appeler `recalculer`.

### 3. Cycle de vie

```mermaid
sequenceDiagram
  participant V as Vue (iframe)
  participant H as Hôte
  participant S as Serveur MCP
  H->>S: tools/list
  H->>S: resources/read (ui://…)
  S-->>H: HTML
  H->>V: charge le HTML dans l'iframe
  V->>H: ui/initialize
  H-->>V: capacités et contexte (thème…)
  V->>H: ui/notifications/initialized
  H->>V: ui/notifications/tool-input
  H->>S: tools/call estimer-automatisation
  S-->>H: content + structuredContent
  H->>V: ui/notifications/tool-result
  Note over V: un curseur bouge
  V->>H: tools/call recalculer
  H->>S: tools/call recalculer
  S-->>H: résultat
  H-->>V: résultat
  Note over V: clic sur « Envoyer »
  V->>H: ui/message
```

Trois points à retenir :

- **La poignée de main est obligatoire.** L'hôte ne doit rien envoyer à la vue avant `ui/notifications/initialized`.
- **Les gestionnaires se posent avant `connect()`.** `tool-result` peut arriver juste après l'initialisation. Dans `src/mcp-app.ts`, `app.ontoolresult` est donc défini avant `await app.connect()`.
- **La vue peut démarrer avant la fin de l'outil.** La spécification autorise l'hôte à lancer les deux en parallèle, et même à transmettre les arguments au fil de leur génération (`tool-input-partial`). La démonstration ne le fait pas : elle attend que la vue soit prête, puis appelle l'outil.

### 4. Les deux canaux de données

L'outil renvoie le même résultat sous deux formes, qui n'ont pas le même destinataire :

```json
{
  "content": [{ "type": "text", "text": "« Trier les factures… » : 10.8 h gagnées par mois…" }],
  "structuredContent": { "heuresParMois": 10.8, "semainesPourRentabiliser": 2.4 }
}
```

- `content` est destiné au modèle et aux hôtes sans interface. La spécification l'exige même quand une interface existe : c'est la solution de repli.
- `structuredContent` alimente la vue. Selon la spécification, il n'est pas ajouté au contexte du modèle. On peut donc y mettre des données volumineuses sans consommer de tokens.

### 5. Les interactions

Quand un curseur bouge, la vue émet un `tools/call` standard, que l'hôte relaie au serveur (message réel, arguments abrégés) :

```json
{ "jsonrpc": "2.0", "id": 1, "method": "tools/call",
  "params": { "name": "recalculer", "arguments": { "minutes": 30, "foisParSemaine": 10 } } }
```

**Le modèle n'intervient pas** : ni token, ni délai de génération. En contrepartie, il ignore ce que l'utilisateur a réglé. Il existe deux façons de le lui dire :

| Méthode | Effet | Utilisée ici |
| --- | --- | --- |
| `ui/message` | Ajoute un message à la conversation et peut déclencher une réponse | oui, par le bouton |
| `ui/update-model-context` | Met à jour le contexte sans déclencher de réponse ; chaque envoi remplace le précédent | non |

Deux précautions dans le code : les appels sont regroupés (150 ms d'attente après le dernier mouvement), et un numéro de séquence écarte les réponses arrivées trop tard. Sans lui, une réponse lente pourrait écraser un réglage plus récent.

### 6. Le modèle de sécurité

Le HTML vient d'un serveur tiers : l'hôte doit le traiter comme du code non fiable.

- **Iframe isolée.** La vue n'a accès ni à la page de l'hôte, ni à ses cookies, ni à son stockage. Un hôte web doit même intercaler un *proxy de sandbox* servi depuis une autre origine.
- **CSP restrictive par défaut.** Sans déclaration, la politique imposée contient `default-src 'none'` et `connect-src 'none'` : aucune requête réseau, aucun fichier externe. Pour en autoriser, le serveur déclare des domaines dans `_meta.ui.csp` (`connectDomains` pour les requêtes, `resourceDomains` pour les scripts, styles, images et polices).
- **Permissions explicites.** Caméra, micro, géolocalisation et écriture dans le presse-papiers se demandent dans `_meta.ui.permissions`. L'hôte peut refuser.
- **Échanges vérifiables.** Tout passe par des messages JSON-RPC que l'hôte peut valider et journaliser.

Conséquences directes dans ce projet :

- **Un seul fichier HTML.** `vite-plugin-singlefile` intègre le JavaScript et le CSS dans la page, car la CSP par défaut bloquerait un script chargé depuis un CDN.
- **Pas de `<form>`.** L'envoi d'un formulaire est bloqué dans une iframe sans `allow-forms`, sans erreur visible pour l'utilisateur. Le bouton utilise donc un simple événement `click`.

L'isolation ne protège pas de tout : une interface peut toujours afficher un contenu trompeur. Le serveur doit aussi valider ses entrées, puisque rien ne garantit que l'appel vienne de sa propre vue. Ici, les schémas Zod s'en chargent.

### 7. Négociation et repli

Un hôte compatible s'annonce dans son `initialize` :

```json
{ "capabilities": { "extensions": {
  "io.modelcontextprotocol/ui": { "mimeTypes": ["text/html;profile=mcp-app"] } } } }
```

La spécification recommande au serveur de le vérifier (`getUiCapability` dans le SDK) avant de déclarer des outils avec interface. **Ce projet ne le fait pas** : il les déclare toujours et compte sur `content` pour les hôtes sans interface, qui ignorent simplement `_meta.ui`.

### Transport

`main.ts` propose les deux transports MCP :

- **HTTP** (`/mcp`), en mode sans état : chaque requête crée son propre serveur, sans session. C'est simple à répartir sur plusieurs machines, mais le serveur ne garde rien d'un appel à l'autre.
- **stdio**, pour les hôtes locaux comme Claude Desktop, qui lancent le serveur comme un sous-processus. La sortie standard est alors réservée au protocole : un `console.log` corromprait les échanges.

### Les fichiers

| Fichier | Rôle |
| --- | --- |
| `server.ts` | Déclare les deux outils et la ressource `ui://` |
| `mcp-app.html`, `src/mcp-app.ts` | La vue, avec la classe `App` du SDK |
| `src/calcul.ts` | Le calcul et les schémas Zod, partagés par le serveur et la vue |
| `main.ts` | Les transports HTTP et stdio |
| `demo/hote.ts` | Un hôte minimal, avec la classe `AppBridge` du SDK |

## Quand s'en servir

- **Adapté :** exploration de données, réglage de paramètres, formulaires à plusieurs champs, validation avant une action, visualisation de contenus riches.
- **Peu utile :** réponse qui tient en une phrase, ou enchaînement d'outils sans intervention humaine. L'interface ajoute alors du code à maintenir sans rien apporter.

## Tests

```bash
npx nx test mcp-apps
```

Vérifié automatiquement : le calcul, le lien entre outils et interface, la livraison de la page, le refus des entrées invalides.
Vérifié dans Chromium avec la page de démonstration : affichage, curseurs, bouton d'envoi.
**Non vérifié :** l'affichage dans Claude Desktop ou un autre assistant réel.

## Limites

- Le calcul suppose que l'automatisation supprime tout le temps passé à la main.
- Le serveur n'accepte que les connexions de votre ordinateur et n'a pas d'authentification : ne le publiez pas tel quel.
- L'hôte de démonstration n'est pas conforme à toute la spécification. Il utilise une seule iframe `sandbox="allow-scripts"`, sans proxy de sandbox ni CSP, n'annonce pas l'extension dans son `initialize` et ne contrôle pas `visibility`. Ne vous en servez pas pour afficher des apps tierces.

## Sources

- [Spécification MCP Apps, version 2026-01-26](https://github.com/modelcontextprotocol/ext-apps/blob/main/specification/2026-01-26/apps.mdx)
- [Présentation de MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview.md)
- [Guide de démarrage officiel](https://apps.extensions.modelcontextprotocol.io/api/documents/quickstart.html)
- [Annonce du 26 janvier 2026](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/)
