---
name: "t3-jobs"
id: "324690"
description: "Use when Pascal asks to create, change or audit a recurring T3 Code job, including « créer une job », « modifier une job » or « mettre à jour une veille »."
kind: "dev"
configuration-is-needed: true
---

# Gérer une job T3

T3 Code déclenche la job. Le dépôt dotfiles contient sa procédure. GitHub conserve les rapports. Pascal lit le sommaire dans T3.

Utilise ce parcours pour une tâche récurrente confiée à un agent. Pour un rappel ponctuel, suis `t3-runtime`. Pour une tâche système, conserve son ordonnanceur. Quand le message vient du planificateur, exécute la procédure sans reprogrammer la tâche.

## Retrouver la bonne tâche

1. Charge `fleet` et `t3-runtime`. Lis les consignes du dépôt et `~/projects/dotfiles/docs/jobs/INDEX.md` sur om1 pour les conventions de nommage, le fuseau, les champs et la surveillance
2. Liste les tâches des projets T3 pertinents, y compris les tâches suspendues. Avec `list_scheduled_tasks`, passe chaque `scheduledTaskId` candidat pour lire le texte complet. Relève le projet, le titre, l’horaire, le fil, le mode de session, l’état et la prochaine exécution. Plusieurs horaires peuvent viser le même fichier
3. Compare le texte intégral à la procédure déployée, à la branche par défaut distante et aux PR en cours. Un lien suivi de consignes supplémentaires constitue déjà un écart. Si le fichier manque, récupère la procédure dans le texte T3 et vérifie les dernières exécutions autorisées. Préserve les consignes encore utiles et signale les contradictions que la demande ne tranche pas
4. Pour une rétroaction ou un audit seul, explique la cause et les écarts observés, puis arrête. Pour une modification, laisse les autres jobs et les travaux en cours intacts. Si plusieurs cibles restent plausibles, demande laquelle modifier avant toute écriture

## Versionner la procédure

Dans un worktree de dotfiles, crée ou modifie `docs/jobs/<job>.md` et synchronise son entrée dans l’index. Respecte le modèle de l’index. Garde dans `t3_prompt` une seule ligne qui ouvre le fichier déployé. Par exemple pour une job nommée `example-watch` :

```text
Exécute intégralement ~/projects/dotfiles/docs/jobs/example-watch.md sur OM1.
```

Décris dans le fichier le résultat attendu, les sources, les accès permis, les contrôles et leurs preuves, les reprises, la condition d’arrêt et le traitement des erreurs. Précise le comportement du fil et les alertes autorisées. Pour une veille, compare les derniers constats vérifiés, y compris les tickets fermés. Si la référence manque, indique la limite sans présenter un écart comme nouveau.

Précise dans la procédure ce que Pascal autorise à publier. Pour une veille, limite la publication au ticket de rapport sauf accord explicite. Avant d’ajouter une publication, une alerte ou une dépense, vérifie que Pascal l’a autorisée. Une retouche à une job sans ticket ne suffit pas à autoriser sa publication.

Intègre les règles suivantes à chaque procédure qui publie un rapport. Vérifie que le dépôt de suivi est privé. Pour un dépôt public, exige une autorisation explicite et retire les identifiants de compte et d’exécution, les noms internes, les chemins et les références privées. Utilise alors une référence opaque stable pour retrouver le ticket.

## Rapport de chaque exécution

Effectue toute l’analyse. Réserve la concision au message final en français canadien.

- Crée un ticket GitHub par exécution, même en cas d’échec ou sans changement, dans le dépôt de suivi convenu, par défaut `pascalandy/executive-assistant`. Utilise le label `veille` pour une veille
- Dans le dépôt privé, identifie le passage par la job, l’heure de début avec décalage UTC et l’identifiant d’exécution T3. À la reprise ou après une réponse incertaine, retrouve le ticket ouvert ou fermé de ce passage avant toute création
- Consigne en français le verdict, l’analyse, les constats, les sources, les preuves, les recommandations et les limites. Écarte les secrets et le contenu privé des sessions
- Ferme le ticket après rédaction. Relis-le et vérifie son contenu, son label, son état fermé et sa date de fermeture. Conserve son URL réelle. La fermeture atteste la rédaction du rapport

Choisis le premier cas applicable. Remplace `URL` par le lien réel.

1. ⚪ Contrôle nécessaire incomplet, publication, relecture ou fermeture non confirmée, contenu ou label incorrect. Commence par ⚪, dis ce qui empêche de conclure et si Pascal doit intervenir. Ajoute `[Rapport](URL)` si disponible
2. 🟠 Décision ou action requise. En deux ou trois puces au maximum, commence par 🟠, classe les décisions par priorité, recommande une option et donne la raison essentielle. Termine par `[Rapport](URL)`
3. Tout est vérifié et aucune intervention n’est requise. Réponds sur une seule ligne, exactement ainsi

```text
🟢 Tout est conforme. [Rapport](URL)
```

## Vérifier et activer

1. Lance `just jobs` et les contrôles du dépôt. Compare le chemin de la ligne T3 au fichier et le résumé de l’index au champ `procedure`. Vérifie que `weekly-collect` reconnaît l’exécuteur, le nom et les créneaux T3. Utilise `file-pr` pour livrer le changement
2. Avant toute création ou modification dans T3, attends la fusion autorisée et vérifie que le fichier déployé sur om1 correspond à la version fusionnée. Si cette étape reste en attente, indique ce qui manque et arrête. Une modification du corps seul peut ne demander aucune écriture T3
3. Relis les tâches juste avant d’écrire. Si une personne a modifié le texte ou un champ visé, arrête sans écrire. Réconcilie les consignes dans dotfiles et reprends les contrôles. Demande à Pascal de trancher seulement si le conflit demeure
4. Applique le cas pertinent avec `schedule_task`. Après une réponse incertaine, relis l’état avant de réessayer
   - **Modification**. Garde la tâche et son `scheduledTaskId`. Envoie seulement les champs à changer. Omets `schedule` si l’horaire reste le même. Sinon, reconstruis l’objet complet en conservant les paramètres inchangés, dont `weekdays`
   - **Création autorisée**. Recherche le titre et la procédure sur tous les créneaux, y compris les tâches suspendues. Un créneau supplémentaire doit être voulu. Utilise un fil dont le modèle correspond à l’exécuteur prévu. Passe explicitement `projectId`, `title`, `schedule`, `prompt` sur une ligne, `bindToCurrentThread` et `freshSession`. Pour un fil dédié créé au premier passage, utilise respectivement `false` et `true`. Pour un nouveau fil à chaque passage, utilise `false` pour les deux
5. Relis la tâche par ID. Compare le texte exact à la ligne déployée, vérifie les paramètres conservés et convertis `nextRunAt` dans le fuseau prévu pour une tâche active. Si la vérification échoue, corrige seulement ton changement quand l’état le permet. Sinon, signale l’écart et son effet
6. Distingue la configuration vérifiée du succès d’une exécution. Pour confirmer le résultat, rapproche une exécution du ticket fermé et du sommaire. Attends le passage prévu si aucun essai réel n’est autorisé
