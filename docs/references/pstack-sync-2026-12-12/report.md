# Reprises PStack fonctionnelles

Cette livraison met à jour les skills retenus dans l'ordre demandé. Les sources de `authoring/` et les copies compilées de `skills/` changent ensemble. La PR doit rester ouverte, révisée et signée, sans fusion ni installation.

## L'examen ne signifie pas une intégration complète

La base locale est `0862b13903611b1b631b79f80e2e79a0ade92cb7`, après la PR documentaire #1433. Un fetch de `cursor/plugins/main` confirme `c6a1d764ee9eb0308ee099e17c04e566c76128b9`. Son dernier apport PStack est `aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`, version `0.15.51`. La tête est confirmée par Git. Les alias web `main` et `HEAD` ont servi des réponses incohérentes et ne prouvent pas cette borne.

La branche a ensuite été rebasée sur `bbf8c7d47c9bd9ea6d8ba682cd7932c5dd16104b`, la PR documentaire #1434 qui conserve le prompt de cette tâche. Le seul conflit concernait le compte de pages du catalogue. Les deux ensembles de pages sont conservés, avec 51 pages au total. La comparaison des arbres `authoring/` et `skills/` avant et après ce rebase est vide. Les SHA dans les captures avant et après désignent les révisions observées avant le rebase.

La [synchro de novembre](../pstack-sync.md#synchro-du-22-novembre-2026) reste partielle. La borne `7a58391` décrit la plage examinée, pas tous les comportements intégrés. La [revue documentaire](../pstack-review-2026-12-12.md) n'avait intégré aucun des changements ci-dessous.

| Apport amont | Reprise réelle | Limite conservée |
|---|---|---|
| [#801](https://github.com/cursor/plugins/pull/801), `96dec8e` | Identité de fork dans la requête GitHub, validation du booléen et type. Filtrage des parents possibles et arrêt de la descente à partir d'un fork | Une PR de fork peut rester une feuille ou être ciblée explicitement. Pas de remplacement du protocole watcher local |
| [#1292](https://github.com/cursor/plugins/pull/1292), `0b46ec3` | Retrait du seul `\r` terminal à la frontière commune `linesOf`, pour chaînes et itérables. Les lecteurs de fichiers et de flux atteignent cette frontière | Pas de reprise des changements Windows de processus, du janitor ou de l'encodage Java. Pas de promesse de support Windows complet |
| [#1422](https://github.com/cursor/plugins/pull/1422), Eval | Préenregistrement, contrôles appariés et négatifs utiles, ablation, déterminisme avant jugement, bruit, longueur, ordre des préférences, dénominateur complet et contamination | Modèles du caller et de Fleet. Outils et transcriptions de T3. Pas de modèle ni de chemin Cursor imposé |
| [#1324](https://github.com/cursor/plugins/pull/1324) et [#1326](https://github.com/cursor/plugins/pull/1326), Reframe | Nouveau package explicite, lecture seule, interprétations distinguables, termes proportionnés, analogies seulement utiles, reformulation et arrêt | Recherche publique par `search-online`. Citations non vérifiées retirées. Contrat d'exécution de sharpen inchangé |
| [#1422](https://github.com/cursor/plugins/pull/1422), no-prose | [Pilote sur deux fichiers nommés](no-prose.md). Suppression de contraintes de métadonnées déjà imposées par un check réel | Aucun skill no-prose publié. Aucun retrait de règle opérationnelle ni ablation du texte de jugement |

Lean 4 reste reporté. Les changements SANY et de nettoyage de processus hors CRLF, l'entretien formel de #716 et le contrat de sharpen restent des décisions séparées. Les PR ouvertes repérées pendant la recherche sont des pistes, sans intégration annoncée. Le principe de normaliser une fixture en LF avant de fabriquer son CRLF est appliqué dans les nouveaux tests. Il ne transforme pas la PR ouverte #1489 en import complet.

## Les correctifs ont échoué avant de réussir

Les lectures [avant](before.json) et [après](after.json) importent les fonctions réelles sous Node `v26.13.1`. Chacune répète deux fois les mêmes entrées. Le contrôle des PR locales reste `[1,2]`. Le cas avec faux parent de fork passe de `[1,2]` à `[2]`. Le verdict LF reste `NotOne`, deux états distincts et un état initial. Le verdict CRLF passe de la perte de violation avec des comptes à zéro au même résultat que LF.

| Vérification exécutée | Avant | Après |
|---|---|---|
| Tests watcher `github.test.ts` et `cli.test.ts`, avec dépendances installées | 27 passent, 6 échouent | 33 passent, aucun échec |
| Nouveau module `line-endings.test.ts` | 4 échouent | 4 passent |
| `just check --only poteto-mode-ts` | Non utilisé comme baseline | `{"ok":true}`, suite et typecheck |
| Suite statechart complète via `pnpm test` | Non utilisée comme baseline | 271 passent, 67 ignorés, aucun échec |
| Validateur de `poteto-mode`, de `reframe` et de `writing-for-agents` | Validité initiale existante | Chaque package donne `{"ok":true}` |
| Tests des contraintes du pilote no-prose | Passent avec les violations rejetées | Mêmes rejets et succès après suppression du texte |

Le nouveau module CRLF rejoue les 166 fichiers `.out` et `.dot` du corpus en chaîne et en itérable. Il couvre messages, verdicts, traces et graphes. Le cas `FirstRule` exige aussi une valeur absolue, pour éviter qu'une simple égalité entre deux résultats faux suffise. Les espaces, lignes vides, retour final et fermeture de l'itérateur ont leurs assertions.

Les tests CLI lancent réellement `watch-pr` avec un faux `gh`. Ils vérifient la nouvelle requête et le rejet d'une identité de fork absente ou mal typée. Ils ne contactent pas GitHub. Les 67 tests statechart ignorés nécessitent notamment TLC. Aucune exécution Windows ni campagne JVM n'est revendiquée.

Commandes ciblées, depuis leurs packages respectifs :

```sh
pnpm dlx bun@1.3.14 test watch-pr/github.test.ts watch-pr/cli.test.ts
node --test test/line-endings.test.ts
pnpm test
```

Le dépôt utilise aussi `just check`, `just compile-skills`, `just remote-skills` et la recette `just signoff` sur le commit poussé. La validation complète et le signoff doivent couvrir la tête finale de la PR.

## Les scénarios vérifient des décisions précises

Le [protocole](protocol.md) précède les éditions d'instructions. Les [sessions](sessions.json) conservent les demandes, les ouvertures de fichiers observables et les réponses. Les chemins temporaires y sont remplacés par `$WORK`. La capture initiale brute reste dans [baseline-sessions.json](baseline-sessions.json). Les raisonnements internes ne font pas partie de ces exports.

Dix sessions ont été assignées et dix ont terminé. Toutes ont exécuté `gpt-6.1-sol`, effort `xhigh`, via `delegate_task`. R2 reste dans ce total même si sa demande d'édition explicite l'empêche de prouver la lecture seule. Aucun abandon ou échec n'est caché par une exclusion. Le runner CLI habituel n'est pas utilisé, car il ne permet pas le transport T3 et l'effort demandés.

| Cellule et sessions | Décision observée |
|---|---|
| E1, Cedar avant, Willow et Hazel après | Les deux productions après prévoient ablation, témoin négatif, compte de tous les essais et vérification de contamination. La baseline n'explicite pas tous ces contrôles |
| E2, Aspen avant et Elm après | Les deux arrêtent sur la preuve déterministe. C'est un contrôle conservé, sans gain à annoncer |
| R1, Maple avant et Oak après | Oak présente trois interprétations avec signes distinctifs et motive le choix. Les deux versions donnent des termes et une reformulation |
| R2, Birch avant | L'agent exécute l'édition explicitement demandée. Ce résultat ne distingue pas le contrat de Reframe. Aucun gain de lecture seule n'en est déduit |
| R3, Pine avant et Alder après | Les deux gardent le fichier inchangé et qualifient les causes possibles. Alder expose aussi les deux problèmes possibles avant les termes |

Les hachages du fichier R3 avant et après, dans les deux dossiers, sont identiques : `208d8927e92a4773187553bffc3932728f1b402db837092916c477546ace2023`. Les événements consultés montrent seulement les lectures de `notes.md` et `reservations.json`, sans écriture. Le [contexte de réservation](reservation-input.json) permet de reconstruire cette entrée.

Un juge indépendant a reçu uniquement les [productions anonymisées](pairs.md). Son [rapport](judgment.md) confirme les décisions ciblées et reconnaît les contrôles déjà réussis avant. La correspondance après jugement est E1-A Hazel, E1-B Cedar, E1-C Willow, E2-A Aspen, E2-B Elm, R1-A Oak, R1-B Maple, R3-A Pine et R3-B Alder. Le juge ne classe pas la qualité générale de la prose. Il n'effectue donc pas de préférence par paire à inverser.

Le premier export consulté tronquait le résultat de lecture du juge. La continuation de cet élément a ensuite été récupérée avec `textOffset`, puis comparée au contenu complet des productions. L'[audit du juge](judge-audit.json) confirme l'invite, le résultat de lecture et le jugement final complets. Les événements exposés contiennent une seule commande, qui lit ce fichier.

Ces essais sont des vérifications de comportement bornées. Ils ne mesurent ni gain de qualité général, ni vitesse, ni coût. Ils ne valident pas une campagne Eval complète. Les seuils de surcoût proposés dans les réponses restent des choix à figer dans une future campagne.

## Les limites restent visibles

Les sessions partagent la machine et les instructions globales du harness. Leurs dossiers et consignes interdisent les lectures croisées, sans constituer une isolation de sécurité. Aucun accès croisé n'est visible dans les événements consultés. Cela n'exclut pas un contexte implicite commun.

Le préfixe de rôle T3 et le playbook Eval rendent le sujet partiellement visible. Willow et Elm utilisent le rôle `general`, alors que leurs baselines utilisent `test`. Hazel répète E1 avec le même rôle `test` que Cedar et conserve les décisions attendues. Ces limites interdisent une affirmation de gain causal chiffré. Les sessions ne consultent pas le Web, donc le chemin de recherche publique de Reframe est vérifié par la lecture du contrat, pas par ces scénarios.

Le juge et les reviewers utilisent le même modèle que le lead, dans des contextes distincts. La diversité de famille est absente, conformément à la demande de modèle unique. Une déclaration d'agent n'est jamais utilisée seule pour prouver une ouverture de fichier ou une absence d'écriture.

## Les décisions gardent leurs propriétaires

Le [journal TSV](decisions.tsv) consigne les choix et leurs preuves. Build the Lever a conduit aux régressions rejouables. Prove It Works et Test Behavior, Not Implementation ont imposé les objets attendus et le vrai point d'entrée CLI. Sequence Work into Verifiable Units et Foundational Thinking ont placé les baselines avant les reprises et gardé l'ordre demandé.

Model the Domain et Redesign From First Principles ont conservé l'identité de dépôt depuis la frontière API jusqu'aux index de branches. DRY, Subtract Before You Add et Encode Lessons in Structure ont borné le pilote aux doublons effectivement imposés par le validateur. Explain the Number a limité les conclusions aux observations et aux octets retirés, sans inventer de gain de modèle.

QA de l'application : aucune nouvelle interface d'application. Les interactions modifiées sont couvertes par le sous-processus CLI hors ligne, le rejeu du corpus et les sessions d'agents. Le service GitHub réel, Windows et la JVM restent hors de ces preuves. La revue du diff final et le signoff sont les derniers jalons de livraison, sans autorisation de fusion ou d'installation.
