# Pilote no-prose sur deux références

Le pilote applique l'inventaire et la suppression de redondances de [no-prose à aa9d1df](https://github.com/cursor/plugins/blob/aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb/pstack/skills/no-prose/SKILL.md). Il ne crée aucun skill no-prose. Il ne retire aucune règle sur la seule hypothèse d'un futur mécanisme.

Le périmètre comprend exactement [skill-format.md](../../../authoring/matt/writing-for-agents/references/skill-format.md) et [checklist.md](../../../authoring/matt/writing-for-agents/references/checklist.md). Ces références courtes possèdent déjà un validateur et des tests de violations. OEM, Fleet, T3, sharpen et les fichiers racine d'instructions sont hors périmètre.

## Inventaire des affirmations

« Mécanisme » signifie qu'un rejet réel existe. « Jugement » couvre le choix humain, une condition d'exécution ou une recommandation que le check ne décide pas. Plusieurs clauses figurent dans une ligne seulement quand elles partagent le même propriétaire et la même décision.

| Fichier et affirmation | Classe et preuve | Décision |
|---|---|---|
| skill-format, BP_13, longueur et alphabet du nom | Mécanisme, `check_name` | Retirer la récitation |
| skill-format, BP_13, tirets de bord et doubles tirets | Mécanisme, `check_name` | Retirer |
| skill-format, BP_13, nom identique au dossier | Mécanisme, `check_name` | Retirer |
| skill-format, BP_13, mots réservés | Mécanisme, `check_name` | Retirer |
| skill-format, BP_13, choix d'un nom concret et cohérent | Jugement | Garder les exemples et conseils |
| skill-format, BP_13, laisser un renommage à la personne | Autorisation, sans mécanisme équivalent | Garder |
| skill-format, BP_14, rôle du déclencheur et mots de la demande | Jugement | Garder |
| skill-format, BP_14, expliquer la fonction seulement si le nom ne suffit pas | Jugement | Garder |
| skill-format, BP_14, longueur de description et XML, y compris un placeholder | Mécanisme, `check_description` | Retirer |
| skill-format, BP_14, catalogues tronqués et règle toujours chargée | Contrainte d'exécution, sans mécanisme équivalent | Garder |
| skill-format, Invocation, accessibilité et coût des trois formes d'invocation | Contrainte d'exécution et jugement | Garder |
| skill-format, Invocation, réserver le routage automatique à un besoin distinct | Jugement | Garder |
| skill-format, Invocation, regrouper les commandes difficiles à retenir | Jugement | Garder |
| skill-format, Invocation, placer le choix de route avant ses détails | Jugement | Garder |
| skill-format, BP_21, phrase d'invocation, mot entre backticks, absence d'acteur | Le validateur émet des avertissements, ignorés par le check global en mode `--errors-only` | Garder la règle et ses raisons |
| skill-format, BP_15, fichier principal court et détails dans des liens | Mécanisme pour le plafond de 500 lignes, avec erreur bloquante. Jugement pour la concision et le choix des détails | Garder les conseils de concision et de chargement progressif. Le pilote retire les doublons de BP_13 et BP_14 |
| skill-format, Layout, rôles des dossiers | Convention et jugement | Garder |
| skill-format, Layout, trois formes de navigation vers les références | Jugement et exemples | Garder |
| skill-format, BP_24, sommaire seulement s'il aide | Jugement | Garder |
| skill-format, BP_27, plateforme, solution de repli et condition d'arrêt | Garde-fou d'exécution, sans mécanisme équivalent | Garder |
| checklist, choix des pratiques pertinentes et limites du validateur | Jugement | Garder |
| checklist, BP_01, chargement progressif et navigation | Jugement. Le check de liens ne décide pas la pertinence | Garder |
| checklist, BP_02, un propriétaire par sens | Jugement | Garder |
| checklist, BP_03 et BP_04, vocabulaire stable et mots familiers | Jugement | Garder |
| checklist, BP_05 et BP_06, instructions positives et suppression du contenu inutile | Jugement | Garder |
| checklist, BP_07, méthode actuelle et déplacement de l'historique | Jugement. Détection des dates seulement partielle | Garder |
| checklist, BP_08, exemples concrets | Jugement | Garder |
| checklist, BP_22 et BP_23, branches, ordre et critères de fin | Jugement | Garder |
| checklist, BP_11, boucles de correction bornées | Garde-fou d'exécution | Garder |
| checklist, BP_12, liens et séparateurs | Le validateur ne couvre que le fichier principal et ses références directes | Garder pour la revue de tous les documents |
| checklist, BP_13, correspondance du dossier et format du nom | Mécanisme, `check_name` | Retirer les contraintes répétées. Garder l'ID et le nom de pratique |
| checklist, BP_14, déclencheur dans les mots de la demande | Jugement | Garder |
| checklist, BP_14, présence, longueur et XML de la description | Mécanisme, `check_description` | Remplacer l'énumération par le nom du contrôle de métadonnées |
| checklist, BP_15, limite du fichier principal et conseil de concision | Mécanisme pour le plafond de 500 lignes, avec erreur bloquante. Jugement pour la concision | Garder le titre de pratique stable et le conseil de concision |
| checklist, BP_24 et BP_25, navigation et outil rejouable seulement si utile | Jugement | Garder |
| checklist, BP_26 et BP_27, prérequis, plateforme et repli | Garde-fous d'exécution | Garder |
| checklist, BP_28, décisions changées et baseline avant édition | Garde-fou expérimental | Garder |
| checklist, BP_21, invocation explicite et absence d'acteur | Avertissement seulement | Garder |
| checklist, Voided, IDs stables et remplacement des pratiques | Mécanisme, `test_validator_ids_match_the_skill_list`, et historique de migration | Garder les identifiants et le registre |

## Le mécanisme existant remplace les contraintes retirées

[check_name et check_description](../../../authoring/matt/writing-for-agents/scripts/validate_skill.py) renvoient des erreurs pour les violations retirées. Le check `skills` de `just check` les applique aux copies compilées. Le validateur est inchangé par cette PR.

La commande suivante passe avant et après la suppression. Ses cas incluent des noms mal formés, des noms trop longs, des mots réservés, des descriptions trop longues, vides ou contenant du XML, et des skills valides. Les tests exigent les statuts d'échec et les diagnostics des violations, ainsi que le succès des cas valides.

```sh
uv run --with pytest pytest -q authoring/matt/writing-for-agents/scripts/tests/test_validate_skill.py -k 'name or description or valid'
```

Le validateur du package donne aussi `{"ok":true}` après modification. Les IDs, titres et cases de la checklist restent inchangés.

| Fichier | Octets avant | Octets après |
|---|---:|---:|
| skill-format.md | 5299 | 4905 |
| checklist.md | 3546 | 3435 |
| Total | 8845 | 8340 |

Ces tailles viennent de `wc -c` sur les deux sources. Elles mesurent seulement les octets retirés, pas une économie de tokens ou un gain d'efficacité. Aucune règle de jugement n'est supprimée. Le pilote s'arrête à cette substitution vérifiée. Aucune ablation des textes survivants n'est lancée et aucun effet sur les modèles n'est affirmé.
