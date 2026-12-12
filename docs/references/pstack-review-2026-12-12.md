# Analyse de pstack au 12 décembre 2026

Cette analyse détermine quels changements de pstack méritent une reprise dans les skills locaux. Elle propose un ordre d’intégration. Elle n’intègre aucun changement de comportement.

## Les bornes distinguent examen et intégration

La comparaison locale porte sur `pascalandy/skills` à `cd1321584b50ba6293109904ec2ca65c1a011a1a`, dans `authoring/poteto/`. Les copies générées et installées ont été comparées à cette source.

Le [commit local b10d3a0](https://github.com/pascalandy/skills/commit/b10d3a034f6b533c0ae5ff23d010a02423ad22f6) nomme la plage de synchro `99743e9..7a58391`. Le [registre](pstack-sync.md#synchro-du-22-novembre-2026) décrit les reprises confirmées du 22 novembre. Cette borne ne signifie pas que tout pstack a été intégré.

[`7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9`](https://github.com/cursor/plugins/commit/7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9) change le logo Gong dans le monorepo. Son arbre pstack déclare la version `0.15.46`.

La tête examinée est [`c6a1d764ee9eb0308ee099e17c04e566c76128b9`](https://github.com/cursor/plugins/commit/c6a1d764ee9eb0308ee099e17c04e566c76128b9). Son dernier apport pstack est `aa9d1df`, version `0.15.51`. Le graphe Git complet contient cinq apports pstack depuis la borne de novembre. Quatre autres fusions conservent exactement l’arbre pstack d’un parent. Le parcours des copies générées retrouve les cinq mêmes apports.

## Cinq apports fusionnés depuis la borne de novembre

Les dates ci-dessous sont celles des commits, converties dans le fuseau de Montréal.

| Commit et date | Apport | Recommandation et cible locale |
|---|---|---|
| `2dd5c0c`, 23 novembre | [Ajouter reframe (#1324)](https://github.com/cursor/plugins/pull/1324) | P2. Ajouter une aide sur invocation explicite pour trouver les termes du métier et reformuler une demande. Package proposé, absent actuellement : `authoring/poteto/reframe/` |
| `9e278fe`, 23 novembre | [Distinguer les problèmes possibles d’une demande vague (#1326)](https://github.com/cursor/plugins/pull/1326) | Reprendre avec reframe. Commencer par deux ou trois interprétations possibles |
| `4d5593e`, 29 novembre | [Ajouter Lean 4 à statechart (#1366)](https://github.com/cursor/plugins/pull/1366) | P3, reporté. Aucun besoin local Lean n’est démontré. Conserver le périmètre TLA+ de `authoring/poteto/statechart/` |
| `eb55343`, 30 novembre | [Raccourcir la prose de statechart (#1389)](https://github.com/cursor/plugins/pull/1389) | P3, à adapter. Reprendre seulement les clarifications TLA+ pertinentes. Ne pas documenter le mode Lean absent |
| `aa9d1df`, 3 décembre | [Renforcer Eval et ajouter no-prose (#1422)](https://github.com/cursor/plugins/pull/1422) | P1 pour `poteto-mode/playbooks/eval.md`. P2 pour un pilote borné de no-prose. Adapter aussi la recette reframe |

Ces cinq apports sont examinés, pas intégrés par cette livraison. Les manifests, les copies de distribution et les choix de modèles Cursor ne constituent pas des fonctionnalités locales à importer.

## Corriger les lacunes prouvées avant d’ajouter des outils

Deux lacunes antérieures à la borne de novembre ont été reproduites sur les fonctions locales inchangées, avec Node `v26.13.1`.

| Lacune et preuve | Reprise recommandée |
|---|---|
| `orderStack` reçoit une PR locale et un fork dont le nom de branche ressemble à son parent. Il retourne `[1,2]` au lieu de `[2]` | P1. Reprendre [le filtrage des forks (#801)](https://github.com/cursor/plugins/pull/801) dans `poteto-mode/scripts/watch-pr/github.ts`. Garder le protocole T3 et les adaptations locales des reviews |
| Le verdict TLC enregistré `FirstRule/verdict-1.out` identifie `NotOne` en LF. Après conversion en CRLF, `readMessages` et `readVerdict` perdent la violation et le compte des états | P1. Reprendre [le parsing CRLF (#1292)](https://github.com/cursor/plugins/pull/1292) dans les frontends de statechart |

La reproduction importe les fonctions réelles et utilise une fixture existante. Elle ne lance ni GitHub ni TLC. Elle prouve ces deux écarts, pas le fonctionnement complet du watcher ou de la JVM.

Les autres correctifs TLA+ de [la mise à jour #1236](https://github.com/cursor/plugins/pull/1236), dont SANY et le nettoyage des processus, demandent une reproduction ciblée lors de leur reprise. Ils restent distincts de l’extension Lean.

## Adapter Eval en priorité

Le playbook Eval local ne contient pas tous les contrôles ajoutés par [#1422](https://github.com/cursor/plugins/pull/1422). Reprendre le préenregistrement des variantes et seuils, les contrôles comparables, l’ablation et les contrôles négatifs utiles. Préférer les vérifications déterministes avant un essai de modèle. Contrôler le biais de longueur, inverser l’ordre des jugements et répéter quand le bruit peut changer la décision. Compter tous les essais assignés et déclarer la contamination possible.

Conserver les modèles choisis par Fleet, le runtime T3 et le périmètre des transcriptions du projet. Déclarer les événements inaccessibles. Une auto-revue ne remplace pas une vérification indépendante. Les gains annoncés dans les évals amont ne sont pas des gains mesurés pour les modèles actuels de Pascal.

## Borner les ajouts proposés

Reframe complète sharpen et le glossaire de domain-ontology. Son intérêt est de préciser le problème avant l’exécution. Garder son invocation explicite, sa lecture seule et le passage par search-online pour les sources publiques. Proportionner le nombre de termes au problème et nommer les limites des analogies.

La méthode no-prose de [#1422](https://github.com/cursor/plugins/pull/1422) inventorie les affirmations et cherche les mécanismes qui pourraient les faire respecter. `correct` et Encode Lessons in Structure couvrent déjà une partie de ce besoin. Tester cette méthode sur quelques fichiers nommés avant de créer un nouveau skill. Ne supprimer une règle opérationnelle qu’après preuve qu’un mécanisme réel la remplace. Les essais de modèle ne sont pas exécutés dans cet examen.

Reporter Lean 4. Son module et son audit augmentent le périmètre sans besoin local démontré. Cette analyse lit le contrat et les composants principaux, sans prouver la correction de l’extracteur Lean.

## Recouper les décisions historiques avec les sources actuelles

La plage `99743e9..7a58391` contient 44 apports et neuf fusions sans contenu pstack supplémentaire. La comparaison source montre une reprise sélective.

| Composante | État constaté et suite proposée |
|---|---|
| Versions courtes des principes et de Prove It Works | Le refus général des textes courts d’octobre est historique. [Dix corps ont été raccourcis en novembre](https://github.com/pascalandy/skills/commit/8241e70b0a8b1cd8e2aa477404c0e9b71018e18d). Les autres adaptations restent à examiner individuellement |
| [Suivi autonome et workers (#491)](https://github.com/cursor/plugins/pull/491) | Partiellement repris. Garder les réveils et checkpoints T3, les workers neufs et la propriété de file-pr. Ne pas ajouter une deuxième boucle de statut |
| [Choix d’effort et planification (#613)](https://github.com/cursor/plugins/pull/613) | L’effort reste à Fleet. Orchestrate a été retiré. Les réductions amont ne remplacent pas le plan local, `check-plan` et ses exceptions bornées |
| [Pronoms neutres (#362)](https://github.com/cursor/plugins/pull/362) | Retouche possible, encore absente de certains playbooks. Aucune nouvelle boucle de statut nécessaire |
| Contrat de sharpen | Le skill local exécute la tâche. L’amont rend seulement un prompt réécrit. Décider ce contrat séparément avant de reprendre ses changements |
| [Entretien de la vérification formelle (#716)](https://github.com/cursor/plugins/pull/716) | Absent et reporté. `maintain-verification-skill` entretient une feature map et ne remplit pas ce contrat |
| `worker.md` et routage Opus-first | Ne pas importer tels quels. Les autorisations OEM, les briefs et les règles du dépôt gardent priorité. Les modèles restent gérés localement |

## Les PR ouvertes restent des pistes

Au relevé du 12 décembre, les 25 pages ouvertes contiennent 622 numéros distincts. Le filtre de titres retient 144 candidats liés à pstack, statechart ou recall. Deux titres ambigus ont aussi été inspectés. Quarante-sept descriptions ont été lues et 99 anciens candidats restent inventoriés par titre seulement.

L’examen des PR ouvertes n’est pas exhaustif par fichier. Une PR qui touche pstack sans le nommer peut échapper au filtre. Les descriptions restent des affirmations des auteurs. Les diff complets ne sont pas audités. Leurs SHA ont été relevés après la lecture, sans prouver la correspondance entre chaque phrase et chaque blob.

Trois propositions méritent une vérification séparée dans leur règle propriétaire.

- [Vérifier l’activation des checks opt-in (#1327)](https://github.com/cursor/plugins/pull/1327)
- [Respecter la source canonique des blocs gérés (#1442)](https://github.com/cursor/plugins/pull/1442)
- [Repérer l’état partagé entre worktrees (#1363)](https://github.com/cursor/plugins/pull/1363)

Aucune PR ouverte n’est déclarée intégrée ou prête à reprendre sur la seule base de sa description.

## Reproduire le périmètre fusionné

Dans un clone complet de `cursor/plugins`, remplacer le chemin de l’exemple par celui du clone. Ces commandes lisent les SHA figés et n’actualisent aucune borne.

```sh
PSTACK=/chemin/vers/cursor-plugins
git -C "$PSTACK" rev-parse --is-shallow-repository
git -C "$PSTACK" merge-base --is-ancestor 7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9 c6a1d764ee9eb0308ee099e17c04e566c76128b9
git -C "$PSTACK" log --full-history --reverse --format='%H %cI %s' 7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9..c6a1d764ee9eb0308ee099e17c04e566c76128b9 -- pstack
git -C "$PSTACK" log --no-merges --format='%H' 7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9..c6a1d764ee9eb0308ee099e17c04e566c76128b9 -- harness/pstack scripts/generate-pstack-harness-trees.mjs scripts/check-pstack-docs.mjs
```

Le premier résultat attendu est `false`, le deuxième sort avec `0`. Le premier log donne neuf entrées, dont les cinq apports du tableau. Le second log retrouve les cinq SHA sans les fusions. Les assertions d’audit ont aussi comparé l’arbre pstack de chacune des quatre fusions à ses parents.

Les relevés web restent datés. Les pages de recherche et certaines pages d’arborescence ont échoué avec `Internal Error ()`; les pages primaires de PR et de commits restaient accessibles. L’exhaustivité fusionnée repose sur Git, pas sur ces pages. Aucun eval de modèle, test Lean, test JVM ou test Windows n’a été exécuté.
