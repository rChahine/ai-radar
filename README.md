# ai-radar

Chaque semaine, une nouveauté de l'IA transformée en petit projet qui fonctionne.

L'objectif est de comprendre les nouvelles pratiques (agents, MCP, RAG, automatisation…) en les essayant. Le code de chaque projet reste court. Son README explique le concept en détail : architecture, protocole, choix techniques, sécurité et limites.

> Les projets sont écrits par Claude, l'assistant IA d'Anthropic, à partir d'une veille hebdomadaire. Ce sont des démonstrations pour apprendre, pas du code prêt pour la production.

## Projets

| Date | Projet | Ce qu'il montre | Langage |
| --- | --- | --- | --- |
| 2026-12-29 | [memory-receipts](projects/memory-receipts) | Empêcher la mémoire d'un agent de lui donner des droits, grâce à des reçus d'autorisation | Python |
| 2026-12-22 | [mcp-apps](projects/mcp-apps) | Un outil MCP qui affiche une interface interactive dans la conversation | TypeScript |

## Démarrer

Il faut [Node.js](https://nodejs.org) 20 ou plus récent. Le README de chaque projet indique s'il lui faut autre chose.

```bash
git clone https://github.com/rChahine/ai-radar.git
cd ai-radar
npm install
npx nx demo mcp-apps
```

## Commandes utiles

| Commande | Effet |
| --- | --- |
| `npm run projets` | Liste les projets |
| `npx nx demo <projet>` | Lance la démonstration d'un projet |
| `npx nx test <projet>` | Teste un projet |
| `npm test` | Teste tous les projets |

## Organisation

Le dépôt est un monorepo [Nx](https://nx.dev) : tous les projets sont dans `projects/`, et les mêmes commandes fonctionnent partout, quel que soit le langage.
