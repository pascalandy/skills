# Prompt pour mettre à jour les skills PStack

Ce bloc reprend tel quel le prompt partagé dans la conversation. Copier le bloc dans une nouvelle session pour lancer l’intégration des changements amont.

```text
$poteto-mode $tool-call-delegation $file-pr $full-stop

Mets réellement à jour les skills issus de PStack dans pascalandy/skills.

Lis d’abord la documentation du dépôt :
- docs/references/pstack-sync.md
- docs/references/pstack-review-2026-12-12.md
Ces documents sont dans la PR #1433 si elle n’est pas encore fusionnée.

Vérifie l’amont actuel dans cursor/plugins/pstack. La synchro de novembre était partielle : distingue ce qui a été examiné de ce qui a réellement été intégré.

Implémente les reprises pertinentes dans cet ordre :
1. Correctifs prouvés : filtrage des forks (#801) et parsing CRLF (#1292)
2. Contrôles du playbook Eval (#1422)
3. Reframe (#1324, #1326) sur invocation explicite, en lecture seule
4. Pilote no-prose (#1422) sur quelques fichiers nommés

Préserve les adaptations OEM, Fleet et T3. Reporte Lean 4 et toute modification du contrat de sharpen.

Modifie les sources dans authoring/, puis régénère skills/. Garde la procédure, les décisions et les bornes de synchronisation dans docs/, hors du contexte d’exécution des skills.

Utilise uniquement delegate_task dans T3 pour déléguer, avec Codex Astra 6.3 medium. Prouve chaque correctif avant/après et vérifie les changements de comportement avec des scénarios adaptés.

Ouvre une PR d’implémentation distincte, fais-la réviser et obtiens le signoff. Laisse-la ouverte, sans fusion ni installation.

Le livrable attendu est une mise à jour fonctionnelle des skills, accompagnée des preuves et des décisions d’intégration.
```
