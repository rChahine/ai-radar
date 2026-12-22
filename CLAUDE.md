# Conventions du dépôt

Monorepo Nx public. Un projet par dossier dans `projects/`, une nouveauté IA par projet.

## Ajouter un projet

1. Créer `projects/<nom>/`, avec un nom court en minuscules et tirets, sans date. Ne pas réutiliser un nom existant.
2. Définir les cibles `test` et `demo` (et `build` si besoin) :
   - TypeScript ou JavaScript : dans les `scripts` de `package.json`, avec `"name": "<nom>"` et `"private": true`. Lancer `npm install` à la racine pour mettre à jour `package-lock.json`. Utiliser `typescript` `^6.0.0` : Nx 24.1 n'accepte pas encore la version 7.
   - Python ou autre : dans un `project.json`, avec l'exécuteur `nx:run-commands` et `"cwd": "{projectRoot}"`. Fixer les versions dans `requirements.txt` et utiliser un environnement `.venv` propre au projet.
3. Écrire un `README.md` en français, clair pour un débutant : ce que c'est, pourquoi c'est nouveau, essayer, comment ça marche, ce qui a été testé ou non, limites, sources.
4. Ajouter une ligne en haut du tableau « Projets » du `README.md` racine.
5. Lancer `npx nx run-many -t build test` : tout doit passer.
6. Vérifier que `npm ci` puis les tests passent dans une copie neuve du dépôt, sans `node_modules`.

## Règles

- La démonstration doit marcher sans clé d'API (réponses simulées si nécessaire). Fournir un `.env.example` si une clé est utile.
- Jamais de secret, de donnée personnelle ni de chemin local : le dépôt est public.
- Ne pas modifier les autres projets en ajoutant le sien.
- Un commit par projet, poussé directement sur `develop`, sans pull request. Jamais de `push --force`.
