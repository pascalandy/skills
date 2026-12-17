---
name: "catch-up"
id: "452426"
description: "Use only when explicitly invoked as `catch-up`, `catch up`, or `catch me up`."
kind: "general"
---

# Catch-up

Détermine si ce fil mérite encore mon attention. Vérifie d’abord les faits selon la section « Avant de choisir ». Commence ta réponse par le titre du seul cas qui s’applique. Vise 15 secondes de lecture.

- **A — Terminé**. Nettoie les ressources du fil et classe-le dans T3 Code
- **B — Il faut continuer**. Garde le fil actif et indique la prochaine action

L’appel à `catch-up` autorise le nettoyage et le classement décrits en A et la mise à jour locale décrite en B. N’interroge pas GitHub. Ne modifie aucune PR ni aucun billet.

## A — Terminé

Choisis A uniquement si tu as confirmé que l’objectif est atteint ou que le besoin a disparu. Vérifie qu’aucun travail, rapport, suivi ou choix ne reste dû. Dans le doute, choisis B.

Dans T3 Code, vérifie d’abord la file avec `t3_queue` et `action: "list"`. Si un message attend ou qu’une tâche dépend encore du fil, passe en B avant tout nettoyage.

Arrête uniquement les ressources temporaires que ce fil a lancées et qui ne servent plus, comme un serveur de développement, un tunnel ou une prévisualisation. Utilise l’identifiant consigné de la tâche, le PID après vérification de la ligne de commande ou le nom exact de la ressource. Ne cible jamais un port, un nom de processus ou un motif. Préserve les données partagées, les modifications locales de l’utilisateur et toute ressource non identifiée. Signale ce que tu laisses en place.

Si le nettoyage échoue, passe en B. Hors de T3 Code, donne directement le bilan, sans tenter de classer la conversation. Dans T3 Code, termine dans cet ordre.

1. Vérifie les obligations de fin de fil de `t3-runtime`, notamment les rapports, les fils lancés et les tâches planifiées. Si le fil surveille encore une PR dont le suivi est terminé, appelle `unwatch_pull_request` pour cette surveillance seulement. Une PR liée ne suffit pas à prouver que le suivi est terminé
2. Si une étape échoue ou qu’une obligation subsiste, garde le fil actif et explique le blocage en B. Ne lance aucune mise à jour Git pour résoudre un problème de classement
3. Fais de `t3_thread_organize` avec `action: "settle"`, sans `threadId`, ton **dernier appel d’outil**. Vérifie dans sa réponse que `settlesWhenTurnEnds` vaut `true`. Sinon, indique en B que le classement reste à confirmer. N’appelle plus aucun outil

Réponds **A — Terminé**. Rappelle l’objectif et le résultat ou la raison de l’abandon. Résume le nettoyage effectué et indique si le classement est prévu en fin de tour. Hors de T3 Code, dis que je peux fermer la conversation.

> **A — Terminé**
>
> La mention « Brouillon » a disparu du site public. J’ai arrêté le serveur de prévisualisation. T3 classera ce fil à la fin du tour.

## B — Il faut continuer

**Il reste du travail, une décision ou une vérification.** Laisse le fil actif. Préserve les tâches et les suivis encore utiles.

### Si le code doit évoluer

1. Identifie le dépôt, le worktree et la base locale de la tâche. Dans T3 Code, `t3_worktree_status` décrit uniquement le worktree du fil courant. Vérifie la cible dans Git. Compare les changements de la base depuis le point de divergence aux hypothèses du code, notamment les API, les invariants et les chemins déplacés ou supprimés
2. Si l’approche ne convient plus, explique la plus petite adaptation viable. Si la base est incertaine, que le worktree contient des modifications ou qu’un autre agent y travaille, préserve le travail en place. Dans ces cas, arrête la mise à jour et passe au bilan
3. Rebase uniquement si tu peux confirmer que la branche de travail est propre, non publiée, réservée à ce fil et en retard sur sa base. Sinon, passe au bilan. Note l’ancien HEAD et le point de divergence. Lance `git rebase --no-update-refs <base>` sur la base locale vérifiée pour préserver les autres branches, sans `fetch` ni `push`. En cas de conflit, annule uniquement le rebase que tu viens de lancer et signale le blocage
4. Compare les séries de commits avec `git range-diff <divergence>..<ancien-HEAD> <base>..HEAD`. Vérifie que l’intention est préservée et lance les contrôles ciblés. Signale les écarts ou les échecs. Un rebase sans conflit ne suffit pas à valider le résultat

### Bilan

Réponds en trois puces au plus, sans journal de commits.

- Rappelle l’objectif
- Indique ce qui est fait et ce qui reste. Situe le travail dans la feuille de route si elle existe. Si tu as vérifié le code, précise le résultat, les contrôles et les blocages
- Recommande la prochaine action et nomme le responsable. Si personne ne s’en charge, propose qui devrait le faire. Précise si je dois intervenir. Si une décision m’appartient, motive ta recommandation

> **B — Il faut continuer**
>
> - Tu voulais retirer la mention « Brouillon » du site public
> - La correction est fusionnée. Sa publication reste à confirmer et aucun agent ne s’en charge
> - Confie-moi la vérification avant de fermer le fil pour confirmer ce que voient les visiteurs

Si la suite exige une autre conversation, termine par un prompt prêt à copier-coller dans un bloc de code. Inclus l’objectif, les décisions, le point de reprise et la prochaine action. Donne les liens utiles sans recopier les documents. Omets les secrets et les renseignements personnels.

## Avant de choisir

Retrouve mon objectif et mes dernières décisions. Distingue ce que j’ai approuvé des propositions de l’agent. Signale tout écart qui change la suite.

Compare le résultat demandé aux preuves du fil et aux fichiers locaux. Le problème existe-t-il encore ? Une autre solution a-t-elle rendu ce travail inutile ? Distingue la fin d’une exécution du résultat attendu. Une fusion seule ne prouve pas une publication.

Dans T3 Code, charge `t3-runtime`. Utilise `t3_thread_list` pour identifier le fil courant et les fils liés à la tâche. Lis au besoin les décisions avec `t3_thread_read` en vue `messages` et les actions avec la vue `activity`. Vérifie les tâches en arrière-plan et le dernier résultat des agents concernés. Si un fil semble absent, lis-le par son identifiant avant de conclure. Ne relance aucun agent pour établir le bilan.
