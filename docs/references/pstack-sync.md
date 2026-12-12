# Synchro avec pstack

poteto-mode et ses skills apparentés viennent de pstack, le plugin de Lauren Tan publié dans [cursor/plugins](https://github.com/cursor/plugins/tree/main/pstack) sous licence MIT, reproduite dans [la licence conservée avec le skill](../../authoring/poteto/poteto-mode/references/LICENSE). Cette note de maintenance du dépôt garde la base de chaque synchro, pour que la suivante parte d'un point connu.

Les chemins du skill cités ci-dessous sont relatifs à [sa source](../../authoring/poteto/poteto-mode/).

## Lancer une mise à jour

Copier [le prompt d’intégration des skills PStack](pstack-update-prompt.md) dans une nouvelle session pour lancer les reprises et leur vérification.

## Adaptation

- L'import du 1er septembre 2026, le commit `15c8f744` de dotfiles, copiait pstack v0.14.5 (`6fecddb`). La synchro du 9 septembre, le commit `91e26ad7` de dotfiles, l'a portée à v0.15.0 (`71ed0d1`)
- Les skills tournent dans T3 Code seulement. `agent-runtime.md` garde ce qui vaut pour tout mécanisme, et le skill `t3-runtime` garde les mécanismes de T3
- Les noms et mécanismes propres à Cursor sont retirés : `Task`, `subagent_type`, `poteto-agent`, `/setup-pstack` et ses règles `.mdc`
- Les principes vivent dans `principles/`, sans frontmatter. L'index de `SKILL.md` dit quand chacun s'applique, et le corps du fichier porte la règle
- `watch-pr` retire la reconnaissance de Cursor et de Bugbot, leurs marqueurs, leur token et leur comptage de passes. Il garde les tokens génériques d’automatisation et extrait `RUN_ID` dans le champ `runId` de chaque fil. La pagination GraphQL garde son champ de protocole `endCursor`. Ce nom générique explique les résultats restants du grep large de #590, dont le critère vise le code propre à ces produits
- Le Laziness Protocol compte les cas réels avant de couvrir une forme d'entrée et refuse les formes restantes avec une erreur claire (#905)
- Les conventions du dépôt réservent `-` aux entrées lues en flux. Les fichiers ouverts sur place, comme SQLite, prennent un chemin, sans exception propre à brigade-mode (#807)
- Le playbook multi-PR écrit le plan. Une pile construite dans la session suit Feature ou Refactoring avec `gh-stack`. Une demande mixte attend le go puis suit la méthode nommée dans le plan, en gardant la priorité d'un playbook qui possède la topologie (#804)
- Un document borné sans changement de code et sans playbook dédié suit `technical-writing` et `unslop`. Les plans multi-PR gardent leur playbook, les docs d'une PR de code restent dans Feature, les conceptions et RFC dans `how` ou `architect`, et les efforts transversaux dans `figure-it-out` (#897)
- L'issue GitHub est le plan multi-PR, publié avant le go avec un tableau des étapes et un court prompt d'implémentation. Le fichier local reste une copie pour `check-plan.mjs`. Les cases d'exécution font citer l'étape dans chaque PR et noter l'état réel après fusion ou ajout à la pile, en nommant qui met l'issue à jour après les fusions suivant la livraison (#924)
- Un déploiement de config, de texte ou un retrait d'outil sans PR qui change une interaction ou un chemin mesuré remplace le squelette et `check-plan.mjs` par une liste avec preuve par fichier nommé pour chaque machine ou dépôt. Elle garde les cases de suivi de l'issue et des étapes de PR. Dès qu'une PR touche ces comportements, toutes gardent le squelette complet (#911)

## Propositions séparées du 12 décembre 2026

Les reprises de la PR globale [#1435](https://github.com/pascalandy/skills/pull/1435) sont proposées dans cinq PR indépendantes sur `main`. Chaque PR porte un seul effet et inclut ses sources et copies générées.

| PR | Skill | Effet à relire |
|---|---|---|
| [#1436](https://github.com/pascalandy/skills/pull/1436) | poteto-mode | Empêcher un nom de branche de fork de servir de parent local de pile |
| [#1437](https://github.com/pascalandy/skills/pull/1437) | statechart | Préserver les violations et comptes TLC avec des lignes CRLF |
| [#1438](https://github.com/pascalandy/skills/pull/1438) | poteto-mode | Contrôler les décisions Eval avant de promouvoir une consigne |
| [#1439](https://github.com/pascalandy/skills/pull/1439) | reframe | Préciser puis reformuler une demande sur invocation explicite, en lecture seule |
| [#1440](https://github.com/pascalandy/skills/pull/1440) | writing-for-agents | Retirer les contraintes de métadonnées répétées dans deux références et déjà imposées par le validateur |

Les 23 fichiers fonctionnels de ces PR correspondent exactement à la proposition initiale. Le [rapport détaillé et ses preuves](https://github.com/pascalandy/skills/blob/ef9047fa2c3f9088fc81919158ef0af1bfbd52bf/docs/references/pstack-sync-2026-12-12/report.md) restent conservés à la tête archivée de #1435. Les exports volumineux ne sont pas recopiés dans les nouveaux diffs.

La tête amont examinée reste celle de l'examen ci-dessous. Ces reprises sélectives ne signifient pas une intégration complète de cette version. Les adaptations OEM, Fleet et T3 sont conservées. Lean 4, le contrat de sharpen et les changements Windows de gestion des processus restent reportés.

## Examen du 12 décembre 2026

Examen documentaire seulement. Les recommandations de [l’analyse datée](pstack-review-2026-12-12.md) ne sont pas intégrées par cette mise à jour du registre.

La borne précédente examinée est `7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9`. La tête examinée est `c6a1d764ee9eb0308ee099e17c04e566c76128b9`, dont le dernier apport pstack est `aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`, version `0.15.51`. Ces SHA bornent l’analyse, pas une intégration complète. La prochaine reprise recoupe les recommandations avec les sources locales avant d’avancer la borne d’intégration.

## Synchro du 22 novembre 2026

La synchro a examiné la plage de `99743e9` à [`7a58391`](https://github.com/cursor/plugins/commit/7a583913eb1b8d1a0ee76753d1a2cf072e7b54f9). Ce dernier SHA désigne une tête du dépôt `cursor/plugins`, pas une version de pstack.

Le [commit local `b10d3a03`](https://github.com/pascalandy/skills/commit/b10d3a034f6b533c0ae5ff23d010a02423ad22f6) nomme cette plage et reprend le texte plus court de Prove It Works avec ses deux règles locales. Le [commit local `8241e70b`](https://github.com/pascalandy/skills/commit/8241e70b0a8b1cd8e2aa477404c0e9b71018e18d) reprend les principes raccourcis avec une clause locale conservée.

Les versions courtes de `how`, `why` et `reflect`, les adaptations de `teach`, `recall` et `blast-radius`, la deadline du watcher et les délimiteurs de code inline de `check-plan` sont aussi repris. Le [commit `c9923fe0`](https://github.com/pascalandy/skills/commit/c9923fe0840ff2b290146afa4d2aae591dd1e8bc) retire Orchestrate et ses scripts; les programmes permanents passent à brigade-mode.

Ces reprises prouvent une synchro partielle ultérieure à celle d’octobre. Le refus général des textes courts ci-dessous est historique. Les listes restent le relevé des décisions du 15 octobre. L’analyse datée précise les écarts encore présents et les décisions à recouper avant une nouvelle reprise.

## Synchro du 15 octobre 2026

Base v0.15.0 (`71ed0d1`), tête examinée `99743e9`, après v0.15.25.

Pour préparer une synchro des principes, lancer `scripts/merge-principles.sh --help` depuis le dossier du skill. La racine locale à passer est celle du dépôt source qui contient `authoring/`. Git avec l’option `--no-lazy-fetch`, jq et awk doivent être installés. Le script prévisualise les corps à comparer sans appliquer la fusion (#732).

Un état `clean` indique seulement une fusion textuelle sans conflit. Lire les changements de chaque corps avant de les reprendre, notamment les coupes classées dans « Laissés » ci-dessous. L’aperçu ne change ni la base enregistrée ni les décisions de cette note.

Pris :

- L'étiquette de preuve sur chaque affirmation (#341) et la règle d'autonomie complète (#414)
- Les workers neufs par défaut (#491), pour tout mécanisme, dans `agent-runtime.md`
- Les quatre principes réécrits et validés par évals (#633). Fix Root Causes y est fusionné avec la méthode `diagnose`
- Le principe Explain the Number (#491), sans `benchmark-checklist`
- Les skills `correct` (#494) et `sharpen` (#615). L'échelle des mécanismes vit seulement dans Encode Lessons in Structure

Laissés :

- Les coupes faites pour économiser des tokens (#419, #538, #571, #634). Dans les principes, elles comptent sur le frontmatter, absent de `principles/`. Partout, leurs tests ne couvrent qu'Opus 5.5
- Le choix de l'effort selon la tâche (#613). Le `config.toml` de chaque route de brigade-mode garde ce contrôle
- `benchmark-checklist`, `in-your-own-words`, `ketchup`, `poteto-help` et les règles de `poteto-agent`

À examiner : les changements aux playbooks depuis v0.15.0, dont #491, la partie de #613 hors effort, et les pronoms neutres de #362.
