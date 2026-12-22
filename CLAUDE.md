# Conventions du dépôt

Monorepo Nx public. Un projet par dossier dans `projects/`, une nouveauté IA par projet.

## Ajouter un projet

1. Créer `projects/<nom>/`, avec un nom court en minuscules et tirets, sans date. Ne pas réutiliser un nom existant.
2. Définir les cibles `test` et `demo` (et `build` si besoin) :
   - TypeScript ou JavaScript : dans les `scripts` de `package.json`, avec `"name": "<nom>"` et `"private": true`. Lancer `npm install` à la racine pour mettre à jour `package-lock.json`. Utiliser `typescript` `^6.0.0` : Nx 24.1 n'accepte pas encore la version 7.
   - Python ou autre : dans un `project.json`, avec l'exécuteur `nx:run-commands` et `"cwd": "{projectRoot}"`. Fixer les versions dans `requirements.txt` et utiliser un environnement `.venv` propre au projet.
3. Écrire un `README.md` en français, technique et détaillé (voir « Le README d'un projet »).
4. Ajouter une ligne en haut du tableau « Projets » du `README.md` racine.
5. Lancer `npx nx run-many -t build test` : tout doit passer.
6. Vérifier que `npm ci` puis les tests passent dans une copie neuve du dépôt, sans `node_modules`.

## Le README d'un projet

Il s'adresse à un développeur qui découvre le concept : définir chaque terme spécialisé à sa première apparition, puis aller au fond. `projects/mcp-apps/README.md` sert de modèle. Il doit couvrir :

1. **Le concept :** le problème résolu, ce qui existait avant, les idées clés, l'architecture avec un schéma Mermaid.
2. **Essayer :** les commandes, depuis la racine du dépôt.
3. **Le fonctionnement en détail :** étapes, protocole ou algorithme, structures de données, avec des extraits réels (messages, sorties, code du projet) et non inventés.
4. **Les choix techniques :** pourquoi cette solution, quelles alternatives, quels compromis (coût en tokens, latence, complexité).
5. **La sécurité et les pièges**, dont ceux rencontrés en écrivant le projet.
6. **Quand s'en servir, et quand l'éviter.**
7. **Ce qui a été testé ou non, les limites**, et les écarts avec la spécification ou la documentation.
8. **Les sources :** spécification, documentation ou article d'origine en priorité.

Vérifier chaque affirmation technique dans une source d'origine ou en exécutant le code. Expliquer avec ses propres mots, sans recopier la documentation.

## Règles

- La démonstration doit marcher sans clé d'API (réponses simulées si nécessaire). Fournir un `.env.example` si une clé est utile.
- Jamais de secret, de donnée personnelle ni de chemin local : le dépôt est public.
- Ne pas modifier les autres projets en ajoutant le sien.
- Un commit par projet, poussé directement sur `develop`, sans pull request. Jamais de `push --force`.
