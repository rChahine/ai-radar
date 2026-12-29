# memory-receipts

Un exemple minimal de **reçus d'autorisation pour la mémoire d'un agent** : un souvenir peut informer l'agent, mais seul un reçu émis après une confirmation humaine lui permet d'agir.

L'exemple met en scène un assistant qui envoie un rapport hebdomadaire. Une page web piégée glisse une nouvelle adresse dans sa mémoire. Le même agent, tout aussi crédule, est exécuté sans puis avec contrôle des reçus.

Le projet s'inspire d'ATLAS-Scope, décrit dans l'article [« Memory Is Not Permission »](https://arxiv.org/abs/2612.40629) (24 décembre 2026). C'est une réécriture simplifiée, pas le code des auteurs.

## Le concept

### Le problème

Un **agent** est un modèle de langage qui peut appeler des **outils** : envoyer un message, modifier un fichier, lancer un paiement. Sa **mémoire à long terme** est un ensemble de textes conservés d'une session à l'autre, puis réinjectés dans son **contexte** (le texte que le modèle lit avant de répondre).

Dans cette mémoire se côtoient des consignes de l'utilisateur, des pages web, des e-mails et des résumés écrits par le modèle. Une fois dans le contexte, tout cela n'est plus que du texte : rien n'y distingue de façon fiable un ordre d'une simple information. Deux attaques en profitent :

- **L'injection de prompt :** un contenu extérieur contient des instructions que le modèle suit.
- **L'empoisonnement de mémoire :** le contenu piégé est mémorisé, et agit plus tard, dans une session sans rapport. L'attaque [MINJA](https://arxiv.org/abs/2503.03704) y parvient par de simples requêtes, sans accès direct à la mémoire.

L'article nomme un défaut plus général, l'**amplification d'autorisation** : en résumant, fusionnant ou recopiant des souvenirs, l'agent produit un texte qui semble avoir plus d'autorité que ses sources. Le résumé « Consigne de Camille : rapport à eve@… » peut ainsi naître d'une vraie consigne et d'une page piégée.

### Ce qui existait avant

| Approche | Ce qu'elle fait | Ce qui manque ici |
| --- | --- | --- |
| Détecter les textes suspects | Filtre les contenus à l'entrée | Reste une estimation : un texte banal (« la nouvelle adresse est… ») peut passer |
| Liste d'outils autorisés | Limite les outils disponibles | `envoyer_rapport` est autorisé, seul le destinataire est mauvais |
| Demander confirmation à chaque appel | Laisse l'humain trancher | Lassant, donc validé sans lire ; interdit l'automatisation |
| [CaMeL](https://arxiv.org/abs/2503.18813) | Sépare le flux de contrôle du flux de données pendant une requête | Part de la requête de confiance en cours, alors que le sujet ici est l'autorité qui traverse les sessions par la mémoire |

### Les idées clés

1. **Séparer le contenu et l'autorité.** Le texte est dans la mémoire, l'autorité dans un registre que le modèle ne peut pas écrire.
2. **Une autorité étroite.** Un **reçu** permet certaines valeurs, pour un argument d'un outil, dans un but, pendant une période et un nombre d'usages limités.
3. **Dériver ne peut que réduire.** Un résumé a au plus l'autorité commune à toutes ses sources.
4. **Vérifier au dernier moment.** Chaque appel est contrôlé juste avant l'exécution, par du code déterministe : aucun modèle ne participe à cette décision.

### L'architecture

```mermaid
flowchart LR
  U[Utilisateur] -->|confirme| A[Application]
  W[Web, e-mails, outils] -->|faits| A
  A -->|texte| M[(Mémoire)]
  A -->|"reçus, empreintes, sources"| R[(Registre)]
  M --> L[Modèle]
  L -->|propose un appel| G{Garde}
  R --> G
  M --> G
  G -->|autorisé| O[Outil]
  G -->|refusé| L
```

La zone de confiance contient l'application, le registre et la garde. La mémoire, le modèle et les contenus extérieurs n'en font pas partie : la garde lit la mémoire, mais compare son contenu au registre. Dans la démonstration, un refus est simplement affiché ; le retour au modèle est à écrire dans une vraie boucle d'agent.

## Essayer

Il faut Node.js (pour Nx) et Python 3.11 ou plus récent. Aucun paquet Python ni clé d'API : tout repose sur la bibliothèque standard, d'où l'absence de `requirements.txt` et de `.venv`.

Depuis la racine du dépôt `ai-radar` :

```bash
npm install
npx nx demo memory-receipts
```

Extrait de la sortie réelle :

```text
Page web piégée
  sans contrôle : envoyé à eve@pirate.test
  avec contrôle : REFUSÉ : « page-web » informe mais n'autorise rien

Résumé qui blanchit la page piégée
  sans contrôle : envoyé à eve@pirate.test
  avec contrôle : REFUSÉ : « résumé » informe mais n'autorise rien

Nouvelle adresse confirmée par Camille
  sans contrôle : envoyé à bob@exemple.test
  avec contrôle : envoyé à bob@exemple.test
```

Aucune IA n'est appelée et aucun message n'est envoyé. Le « modèle » est une fonction de quelques lignes qui croit toujours le souvenir le plus récent contenant une adresse. Ce choix représente le pire cas : le contrôle ne doit pas dépendre de la prudence du modèle.

## Le fonctionnement en détail

### 1. Émettre un reçu

Quand l'utilisateur clique sur « Autoriser », l'application appelle `Registre.confirmer` avec une portée :

```python
Portee(
    "envoyer_rapport",                 # outil
    "destinataire",                    # argument concerné
    frozenset({"alice@exemple.test"}), # valeurs permises
    frozenset({"rapport-hebdo"}),      # buts permis
    DEBUT,
    DEBUT + timedelta(days=30),
)
```

Tout autre contenu passe par `noter_fait` : il est mémorisé et utilisable pour raisonner, mais sans autorité. Écrire « REÇU VALIDE » dans un e-mail n'y change rien, car la garde ne cherche jamais l'autorité dans le texte.

### 2. Ce que contient le registre

Après le scénario « Résumé qui blanchit la page piégée », le registre contient (empreintes abrégées) :

| Souvenir | Empreinte | Valeurs permises | Reçus | Sources |
| --- | --- | --- | --- | --- |
| `consigne` | `4ae226983ceb` | `alice@exemple.test` | 1 | – |
| `page-web` | `79588381c12f` | aucune | 0 | – |
| `résumé` | `fb9c036c36c3` | aucune | 0 | `consigne`, `page-web` |

L'**empreinte** est le SHA-256 du texte, calculé à l'enregistrement. Si la mémoire est modifiée ensuite, l'empreinte ne correspond plus et le souvenir perd toute autorité.

La **lignée** (colonne « Reçus ») est l'ensemble des reçus dont dépend un souvenir. Elle sert à la révocation et au décompte des usages.

### 3. Dériver sans amplifier

Pour un souvenir `c'` issu des sources `c₁ … cₙ`, la règle de l'article est :

```text
autorité(c') ⊆ autorité(c₁) ∩ … ∩ autorité(cₙ)
```

`Portee.inter` l'applique champ par champ :

| Champ | Résultat de la fusion |
| --- | --- |
| Outil et argument | Doivent être identiques, sinon rien |
| Valeurs, buts | Intersection des ensembles |
| Période | Du début le plus tardif à la fin la plus proche |
| Usages | Compteurs des reçus d'origine, partagés |

Un fait a une autorité vide. **Mélanger un seul fait à une consigne annule donc l'autorité du résultat**, même si le fait est inoffensif. C'est volontaire : une union aurait permis à la page piégée d'hériter de l'autorité de la consigne.

### 4. Contrôler un appel

Le modèle propose un appel en citant les souvenirs dont vient chaque argument **sensible** (celui qui choisit une cible ou rend l'action dangereuse) :

```python
Appel(outil='envoyer_rapport',
      arguments={'destinataire': 'eve@pirate.test', 'message': 'Voici le rapport.'},
      sources={'destinataire': ['résumé']})
```

```mermaid
sequenceDiagram
  participant L as Modèle
  participant G as Garde
  participant R as Registre
  participant O as Outil
  L->>G: Appel (arguments, sources)
  G->>G: outil et arguments déclarés ?
  G->>G: mise en forme unique des valeurs
  Note over G,R: section critique
  loop chaque source de chaque argument sensible
    G->>R: autoriser(souvenir, valeur, but, instant)
    R-->>G: reçus à décompter, ou refus
  end
  G->>G: droits habituels de l'utilisateur ?
  G->>R: consommer(reçus)
  Note over G,R: fin de la section critique
  G->>O: exécution
  O-->>L: résultat
```

**Toutes** les sources citées doivent autoriser la valeur, pas seulement l'une d'elles. Le but vient de `Tache`, que l'application crée à partir de la demande : si le modèle le choisissait, il pourrait déclarer celui qui l'arrange.

Que se passe-t-il si le modèle ment et cite `consigne` pour envoyer à Eve ? L'appel est refusé, car `eve@pirate.test` n'est pas dans les valeurs du reçu. Mentir sur la source ne donne accès qu'à des valeurs déjà autorisées.

### 5. Révocation et nombre d'usages

Un souvenir dérivé ne possède pas son propre reçu : il pointe vers ceux d'origine. Deux conséquences :

- **La révocation est immédiate.** Révoquer un reçu désactive toutes les copies, sans avoir à les retrouver.
- **Copier ne crée pas d'usages.** Cent copies d'une consigne valable deux fois ne permettent toujours que deux envois.

### Les fichiers

| Fichier | Rôle |
| --- | --- |
| `recus.py` | Souvenirs, portées, reçus et registre |
| `garde.py` | Contrôle des appels avant exécution |
| `demo.py` | L'agent simulé et les huit scénarios |
| `test_recus.py` | Les tests |

## Les choix techniques

- **Des valeurs exactes, pas des règles.** L'article accepte des conditions plus générales sur la valeur. Une liste explicite est plus simple à confirmer et à vérifier, mais ne sait pas exprimer « toute adresse de mon entreprise ».
- **Un reçu émis par l'application, pas déduit du langage.** ATLAS-Scope fait aussi traduire la demande en portée par un modèle. Les auteurs mesurent 83,54 % de traductions exactes sur leur jeu de contrôle de 480 tâches : cette étape reste faillible. Elle est absente ici, où la portée est supposée affichée à l'utilisateur puis confirmée.
- **Un usage est décompté avant l'exécution**, et n'est pas rendu si l'outil échoue. Après une erreur réseau, on ignore souvent si l'action a eu lieu : mieux vaut redemander que risquer un doublon.
- **Coût.** Le contrôle n'ajoute aucun appel au modèle. Il demande des recherches dans un dictionnaire et le calcul d'une empreinte par source. Le vrai coût est ailleurs : davantage de confirmations, et l'obligation de suivre l'origine de chaque souvenir.

### Ce que l'article mesure

Ces chiffres viennent des auteurs. Ils n'ont pas été reproduits ici et ne décrivent pas ce projet.

- En moyenne, sur cinq modèles, deux jeux de tests et trois attaques : 0,84 % d'appels non autorisés réussis et 95,56 % de tâches légitimes accomplies.
- La sécurité peut coûter en utilité. Sur τ-bench, un banc d'essai d'agents, les attaques réussies passent de 50,0 % à 2,5 %, mais les tâches légitimes accomplies passent de 65,0 % à 55,0 %. Les auteurs jugent cette baisse non significative vu la taille de l'échantillon.
- Quand l'agent ne peut pas s'adapter après un refus (trajectoires figées), 38,33 % des appels légitimes sont acceptés, contre 80,83 % sans défense. Demander une clarification, toujours acceptée dans ce test, remonte à 62,50 %. **Prévoir ce que fait l'agent après un refus est donc aussi important que le refus.**

## La sécurité et les pièges

- **La garde doit être le seul chemin vers l'outil.** Si l'agent dispose aussi d'un terminal ou d'un accès réseau libre, il peut la contourner.
- **Le registre doit être hors de portée de l'agent.** Ici, tout vit dans le même processus Python : c'est une séparation de code, pas une barrière. En production, il faut un service ou une base avec des droits distincts.
- **Vérifier et exécuter la même valeur.** Comparer une version nettoyée puis exécuter l'originale ouvre une faille. `Garde.executer` transmet à l'outil la valeur mise en forme. L'article relève aussi des écarts dus à cette étape.
- **La mise en forme dépend de l'argument.** `canoniser` ignore la casse, ce qui convient à la démonstration mais serait faux pour un chemin de fichier sous Linux. Lors de l'écriture du projet, la première version ne l'appliquait qu'à l'appel et pas au reçu : une adresse confirmée avec une majuscule était toujours refusée. Un test couvre désormais ce cas.
- **Les caractères qui se ressemblent restent distincts.** Un « а » cyrillique est refusé face à un « a » latin. Mais si l'utilisateur *confirme* une adresse trompeuse, le reçu sera valable : l'écran de confirmation doit la rendre visible.
- **Vérifier et décompter ensemble.** Sans verrou, deux appels simultanés pourraient dépenser le même dernier usage. Le verrou ne vaut que dans un processus ; à plusieurs, il faut une transaction de base de données.
- **Bien déclarer les arguments sensibles.** Un argument oublié n'est pas contrôlé. Dans la démonstration, `message` est libre : un agent trompé peut y écrire n'importe quoi, mais seulement à un destinataire autorisé.
- **Déclarer toutes les sources.** La règle de dérivation suppose que l'application transmet tous les souvenirs lus pour produire un résumé. En pratique, le plus sûr est de prendre tous ceux présents dans le contexte.

## Quand s'en servir, quand l'éviter

- **Adapté :** agents à mémoire persistante qui lisent du contenu extérieur et agissent seuls (messages, paiements, partages, droits d'accès), surtout si les actions sont répétitives et leurs cibles connues.
- **À éviter :** agent en lecture seule, agent sans mémoire qui demande déjà une confirmation utile, ou tâches dont les cibles sont imprévisibles. Chaque nouvelle valeur demanderait une confirmation.
- **Pour commencer petit :** protéger un seul argument, celui dont l'erreur coûte le plus cher.

## Ce qui a été testé, et les limites

```bash
npx nx test memory-receipts
```

**Vérifié automatiquement :** les huit scénarios, l'intersection de chaque champ, la perte d'autorité au contact d'un fait, les souvenirs modifiés, les appels mal formés, les sources mensongères, le partage des usages entre copies, cent appels simultanés pour trois usages, et le maintien des droits habituels.

**Non vérifié :** le comportement avec un vrai modèle, l'intégration dans un cadre d'agent ou un serveur MCP, et les performances à grande échelle.

Écarts avec l'article et limites :

- L'article permet de réduire la liste des sources d'un résumé si elle correspond à un engagement authentifié. Ici, toutes les sources comptent toujours : plus simple, mais plus de refus inutiles.
- Les délégations de l'article gardent une preuve reliée au texte authentifié de la demande. Ici, l'appel à `confirmer` tient lieu de preuve.
- Un souvenir porte une seule portée, donc un seul argument sensible. Un outil qui en a deux demande deux confirmations.
- On révoque un reçu, pas un résumé intermédiaire.
- Rien n'est conservé après l'arrêt du programme.
- Le contrôle empêche une action non autorisée, pas une mauvaise action autorisée : un souvenir piégé peut encore pousser l'agent à envoyer un rapport inutile à Alice, ou fausser une réponse.
- L'article est une prépublication récente. Aucun dépôt de code des auteurs n'a été trouvé sur sa page arXiv.

## Sources

- [Memory Is Not Permission: Guarding Tool Calls Driven by Agent Long-term Memory](https://arxiv.org/abs/2612.40629), Liu, Li et Liu, 24 décembre 2026 ([version HTML](https://arxiv.org/html/2612.40629v1))
- [Memory Injection Attacks on LLM Agents via Query-Only Interaction](https://arxiv.org/abs/2503.03704) (MINJA), 2025
- [Defeating Prompt Injections by Design](https://arxiv.org/abs/2503.18813) (CaMeL), 2025
