# mcp-apps

Un exemple minimal de **MCP Apps** : un outil pour assistant IA qui affiche une interface interactive au lieu de répondre seulement par du texte.

L'exemple estime le temps gagné en automatisant une tâche répétitive. L'assistant fournit une première estimation, puis vous ajustez les curseurs directement dans la conversation.

## C'est quoi, MCP Apps ?

- **MCP** (Model Context Protocol) est un standard qui permet à un assistant IA d'utiliser des outils externes.
- **MCP Apps** est son extension officielle pour les interfaces : un outil peut être accompagné d'une page HTML, que l'assistant affiche dans un cadre isolé.

L'extension est officielle depuis le 26 janvier 2026. Tous les assistants ne la prennent pas en charge ; les autres reçoivent le résultat sous forme de texte.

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

1. L'assistant appelle l'outil `estimer-automatisation`.
2. L'outil indique l'adresse de son interface : `ui://automatisation/calculateur.html`.
3. L'assistant charge cette page et lui transmet le résultat.
4. Quand un curseur bouge, l'interface appelle l'outil `recalculer`, que le modèle ne voit pas.
5. Le bouton envoie l'estimation dans la conversation.

| Fichier | Rôle |
| --- | --- |
| `server.ts` | Déclare les outils et l'interface |
| `mcp-app.html`, `src/mcp-app.ts` | L'interface |
| `src/calcul.ts` | Le calcul |
| `main.ts` | Démarre le serveur |
| `demo/` | Le faux assistant de la démonstration |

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
- La page de démonstration est simplifiée et ne remplace pas l'isolation d'un vrai assistant.

## Sources

- [Présentation de MCP Apps](https://modelcontextprotocol.io/extensions/apps/overview.md)
- [Guide de démarrage officiel](https://apps.extensions.modelcontextprotocol.io/api/documents/quickstart.html)
- [Annonce du 26 janvier 2026](https://blog.modelcontextprotocol.io/posts/2026-01-26-mcp-apps/)
