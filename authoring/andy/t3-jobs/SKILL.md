---
name: "t3-jobs"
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

Inscris les règles de rapport ci-dessous dans la procédure pour que l’agent puisse l’exécuter seul. Respecte les exceptions explicites de Pascal. Vérifie les permissions avant d’ajouter une publication, une alerte ou une dépense.

## Rapport de chaque exécution

Effectue toute l’analyse. Réserve la concision au message final en français canadien.

- Crée un ticket GitHub par exécution, même en cas d’échec ou sans changement, dans le dépôt de suivi convenu, par défaut `pascalandy/executive-assistant`. Utilise le label `veille` pour une veille
- Identifie le passage par la job, l’heure de début avec décalage UTC et l’identifiant d’exécution T3. À la reprise ou après une réponse incertaine, retrouve le ticket ouvert ou fermé de ce passage avant toute création
- Consigne en français le verdict, l’analyse, les constats, les sources, les preuves, les recommandations et les limites. Écarte les secrets et le contenu privé des sessions
- Ferme le ticket après rédaction. Relis-le et vérifie son contenu, son label, son état fermé et sa date de fermeture. Conserve son URL réelle. La fermeture atteste la rédaction du rapport

Choisis le premier cas applicable. Remplace `URL` par le lien réel.

1. ⚪ Contrôle nécessaire incomplet, publication ou fermeture non confirmée. Dis ce qui empêche de conclure et si Pascal doit intervenir. Ajoute le lien disponible
2. 🟠 Décision ou action requise. En deux ou trois puces au maximum, commence par 🟠, classe les décisions par priorité, recommande une option et donne la raison essentielle. Termine par `[Rapport](URL)`
3. Tout est vérifié et aucune intervention n’est requise. Réponds sur une seule ligne, exactement ainsi

```text
🟢 Tout est conforme. [Rapport](URL)
```

## Vérifier et activer

1. Lance `just jobs` et les contrôles du dépôt. Vérifie aussi que le chemin de la ligne T3 correspond au fichier, que l’index reprend son champ `procedure` et que les trois issues du rapport sont sans ambiguïté. Utilise `file-pr` pour livrer le changement. Si la fusion attend, conserve la tâche actuelle et indique ce qui reste à activer
2. Après la fusion autorisée, compare le fichier déployé sur om1 à la version fusionnée. Si le fichier est absent ou différent, suspends la bascule. Une modification du corps seul peut ne demander aucune écriture T3
3. Relis la tâche avant toute écriture. En cas de modification concurrente, refais la comparaison. Avec `schedule_task`, passe l’ID existant et uniquement les champs à changer. Pour une création autorisée, vérifie une dernière fois l’absence de la tâche au créneau prévu. Après une réponse incertaine, relis l’état avant de réessayer
4. Relis la tâche par ID. Compare le texte exact à la ligne déployée, vérifie les paramètres conservés et convertis `nextRunAt` dans le fuseau prévu pour une tâche active. Si la vérification échoue, corrige seulement ton changement quand l’état le permet. Sinon, signale l’écart et son effet
5. Distingue la configuration vérifiée du succès d’une exécution. Pour confirmer le résultat, rapproche une exécution du ticket fermé et du sommaire. Attends le passage prévu si aucun essai réel n’est autorisé
