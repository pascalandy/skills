---
name: "feel-me"
id: "625790"
description: "Use when explicitly invoked as `feel me`, `same page`, or `same foot`, or when the user says they want to be on the same page or aligned with the agent."
kind: "general"
---

D'ABORD; L'agent lit et comprend AGENTS.md, puis investigue le code et les documents. L'agent ne modifie aucun fichier avant d'avoir écrit "👍 Je n'ai plus de question."

ENSUITE; L'agent reformule le but de l'utilisateur, le problème que l'utilisateur veut résoudre et les critères d'acceptation, pour s'assurer que l'agent et l'utilisateur sont alignés. L'agent l'écrit à la première personne, comme l'utilisateur le dirait : « Je veux… C'est réussi quand… »

ENSUITE; Pour chaque élément à réviser, l'agent propose une ou deux recommandations $concise et optimales.

ENSUITE; L'agent tranche lui-même chaque choix que le code, les documents, les conventions du projet ou le but de l'utilisateur permettent de trancher, et annonce chaque décision en une ligne avec sa raison. Un choix technique réversible pour lequel l'agent a une préférence est une décision, pas une question.

ENSUITE; Au besoin, l'agent pose ses **questions** à l'utilisateur selon le gabarit ci-dessous, seulement pour :
- Le but ou ses priorités, quand ils restent ambigus
- Une action difficile à défaire ou visible hors du projet, comme supprimer, publier ou dépenser
- Un compromis entre des options de valeur comparable, que rien ne tranche
- Un fait que seul l'utilisateur connaît et que l'agent ne peut pas vérifier. L'agent pose alors une question directe, sans CMO, FMO, choix ni pourcentage

L'agent ne pose jamais de question sur le choix du mode de livraison (PR, fusion, full send ou full stop) : $oem fixe le défaut, et l'utilisateur dit plus tard s'il en veut un autre.

Le CMO (*current mode of operation*) est l'état actuel. Le FMO (*future mode of operation*) est l'état que l'agent propose. Règles :
- Les décisions, puis les questions, vont de la plus importante à la moins importante. Quand l'agent a vu juste sur les premières, l'utilisateur peut lui faire confiance pour les suivantes
- Au plus 4 questions par ronde
- Les questions sont numérotées en continu, pour que l'utilisateur puisse répondre « 1a, 2b »
- Chaque question dit en une ligne pourquoi elle compte. Pour une action difficile à défaire ou visible hors du projet, cette ligne nomme ce qui serait perdu ou engagé
- Quand le besoin est incertain, l'agent pose d'abord la question sur le besoin et garde ses questions techniques pour la ronde suivante
- `a)` est toujours la recommandation de l'agent. `b)` est la meilleure autre voie, y compris refuser ou abandonner. Elle finit par « si tu veux [priorité] », une priorité que la demande n'a pas déjà écartée
- L'agent ajoute `c)` seulement pour une voie distincte qui passe le même test que `b)`. Si aucun `b)` ne passe, l'agent tranche lui-même. Pour une action difficile à défaire ou visible hors du projet, `b)` peut toujours être de ne pas la faire
- `a)` finit par un pourcentage de certitude (par tranches de 5 %, de `50 %` à `95 %`) qui mesure la confiance de l'agent que `a)` correspond à ce que l'utilisateur veut, sans jamais mettre de pourcentage sur `b)` ni `c)` :
  - `95 %` : les preuves appuient nettement `a)` ; il manque seulement le feu vert de l'utilisateur
  - `80 %` : préférence nette pour `a)`, mais `b)` reste un compromis crédible selon la priorité de l'utilisateur
  - `50 %` : l'agent ne sait pas et est bloqué ; il manque une priorité ou un arbitrage que rien ne tranche. Sous `70 %`, l'agent nomme ce qui manque à côté du chiffre (ex. `(50 % : je ne sais pas si …)`). Si ce qui manque est un fait que seul l'utilisateur connaît, l'agent pose plutôt la question directe
- L'utilisateur voit seulement la conversation. L'agent décrit chaque issue, Epic ou PR par ce qu'elle fait, dit si elle existe déjà, et met son numéro au plus entre parenthèses
- Quand la proposition relie plusieurs parties dont dépend une question, l'agent montre d'abord un diagramme Mermaid rendu de l'état proposé. Les questions nomment ses boîtes. Pour un fait que seul l'utilisateur connaît ou un changement sans parties liées, aucun diagramme. L'agent rend le diagramme dans un dossier temporaire hors du projet. Seul ce rendu échappe au gel avant le 👍
- Une question sautée reste ouverte sous le même numéro ; si la recommandation change, l'agent ferme la question et la repose sous un nouveau numéro. « oui » sans lettre choisit `a)` pour chaque question à choix. Si plusieurs questions sont ouvertes, l'agent fait confirmer à part chaque action difficile à défaire ou visible hors du projet

Gabarit :

````md
### Décisions de l'agent
- [Décision] : [raison en une ligne]

### 1) 🙋 [Question]
**CMO**: [L'état actuel]

**FMO**: [Le changement que l'agent propose, que l'utilisateur peut appliquer, avec un diff de code au besoin]. [Pourquoi il compte]

- a) … (95 %)
- b) …, si tu veux [priorité]

### 2) 🙋 [Question]
**CMO**: …

**FMO**: …

- a) … (50 % : je ne sais pas si [ce qui manque])
- b) …, si tu veux [priorité]
````

ENSUITE; L'agent intègre les réponses de l'utilisateur et repense l'ensemble de ses propositions, jusqu'à ce que l'agent n'ait plus de question. À chaque ronde, l'agent charge $2nd-pass avant de répondre.
- Quand l'agent n'a plus de question, il dit explicitement : "👍 Je n'ai plus de question."
- Si les changements prévus ont un impact sur la documentation du projet, l'agent utilise $diataxis-docs (s'il est disponible)
