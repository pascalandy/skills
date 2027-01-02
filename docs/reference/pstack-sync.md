# Synchro avec pstack

`poteto-mode` et ses skills apparentés proviennent de `pstack` dans [cursor/plugins](https://github.com/cursor/plugins/tree/main/pstack) (licence MIT conservée dans [LICENSE](../../authoring/poteto/poteto-mode/references/LICENSE)). Ce registre garde les bornes examinées, les adaptations locales et les points reportés pour préparer la prochaine reprise.

Les chemins de skill ci-dessous sont relatifs à [authoring/poteto/poteto-mode/](../../authoring/poteto/poteto-mode/).

## État des bornes

| Date | Plage ou tête amont examinée | Portée intégrée |
|---|---|---|
| 2026-09-01 / 09-09 | `v0.14.5` (`6fecddb`) → `v0.15.0` (`71ed0d1`) | Import initial et mise à jour complète |
| 2026-10-15 | `71ed0d1` → `99743e9` (après `v0.15.25`) | Étiquettes de preuve, workers neufs (`agent-runtime.md`), 4 principes réécrits, `Explain the Number`, `correct`, `sharpen` |
| 2026-11-22 | `99743e9` → `7a58391` (`v0.15.46` dans le monorepo) | Reprise sélective (`b10d3a03`, `8241e70b`, `c9923fe0`) : principes courts, `how`/`why`/`reflect`/`teach`/`recall`/`blast-radius`, `watch-pr`, `check-plan`, retrait d’Orchestrate au profit de `brigade-mode` |
| 2026-12-12 | `7a58391` → `c6a1d76` (dernier apport pstack `aa9d1df`, `v0.15.51`) | Reprise sélective fusionnée dans cinq PR (#1436 à #1440) ; les bornes ne valent pas intégration complète |

Reprises de décembre 2026 fusionnées sur `main` :
- `#1436` (`poteto-mode`) : filtrage des branches de fork dans `orderStack` (amont #801)
- `#1437` (`statechart`) : préservation des verdicts et comptes TLC avec fins de ligne CRLF (amont #1292)
- `#1438` (`poteto-mode`) : contrôles du playbook `eval.md` (amont #1422)
- `#1439` (`reframe`) : clarification en lecture seule sur invocation explicite (amont #1324, #1326)
- `#1440` (`writing-for-agents`) : retrait des règles de métadonnées déjà imposées par le validateur

Pour préparer une synchro des principes, exécuter `scripts/merge-principles.sh --help` depuis `authoring/poteto/poteto-mode/` (requiert `git --no-lazy-fetch`, `jq` et `awk` ; prévisualise sans modifier le registre).

## Adaptations locales à préserver

- **Vérification.** `create-verification-skill` et `maintain-verification-skill` gardent les commandes de lancement, de pilotage et de capture dans `verify-<app>`. Les procédures vivent dans `docs/qa/`. Ne pas réintroduire les fiches de test sous `features/`
- **Runtime T3 et Fleet.** Les mécanismes propres à Cursor (`Task`, `subagent_type`, `poteto-agent`, `/setup-pstack`, `.mdc`, marqueurs Bugbot dans `watch-pr`, choix d’effort/modèles Opus-first) restent retirés ou remplacés par `t3-runtime`, `fleet` et `oem`
- **Principes.** Fichiers sans frontmatter dans `principles/`, indexés par `SKILL.md` ; `Laziness Protocol` compte les cas réels (#905)
- **Règles de clarté.** `technical-writing` ne garde que les règles absentes de `writing-standard`, et ses documents passent par `writing-standard`. Dans `teach`, `poteto-mode`, `show-me-your-work` et le plan multi-PR, `unslop` porte seul les règles de style qu’il couvre. Ne pas reprendre de l’amont les règles retirées
- **`unslop` court.** Un seul `SKILL.md` pour toutes les langues, limité aux tics d’IA. Ne pas reprendre de l’amont la version longue, la section « soul » ni les règles de la passe STE de `writing-standard`
- **Conventions du dépôt.** `-` réservé aux entrées en flux (#807) ; documents bornés hors code via `technical-writing` et `unslop` (#897) ; plan multi-PR publié sur issue GitHub avec copie locale pour `check-plan.mjs` (#924) et liste de preuves allégée pour les déploiements de config ou de texte (#911) ; priorité du playbook propriétaire de topologie sur demandes mixtes (#804)

## Reporté ou à recouper à la prochaine reprise

- **Reporté.** Lean 4 dans `statechart` (#1366), changement de contrat de `sharpen` (local exécute vs amont réécrit seulement le prompt), entretien formel #716, changements Windows de gestion de processus, et `benchmark-checklist` / `in-your-own-words` / `ketchup` / `poteto-help`
- **À évaluer avant reprise.** Pilote borné de `no-prose` (#1422), correctifs TLA+ SANY et nettoyage de processus (#1236), clarifications TLA+ de #1389, pronoms neutres (#362) et pistes amont alors ouvertes (#1327 checks opt-in, #1442 blocs gérés, #1363 état partagé entre worktrees)
