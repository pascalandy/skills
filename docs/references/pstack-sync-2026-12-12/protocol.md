# Protocole de reprise PStack

Le livrable est une mise à jour fonctionnelle des reprises retenues, dans une PR ouverte, révisée et signée. Aucune fusion ni installation ne fait partie de cette livraison.

## Bornes et séquence

La base locale est `0862b139`, après la PR documentaire #1433. Le fetch de `cursor/plugins/main` donne `c6a1d764ee9eb0308ee099e17c04e566c76128b9`. Le dernier apport PStack est `aa9d1dfec8a1e0a24e6cd71fb4f85d8ce66e75cb`. Ces bornes décrivent l'examen. Le registre principal doit nommer chaque reprise réellement intégrée.

1. Reproduire les collisions de branches de forks et la perte du verdict TLC en CRLF. Ajouter des régressions aux suites existantes, puis reprendre les correctifs.
2. Renforcer Eval avec les contrôles de #1422, en conservant le runtime T3 et le choix des modèles par Fleet.
3. Ajouter Reframe sur invocation explicite, en lecture seule. Garder sharpen inchangé.
4. Inventorier les affirmations de deux fichiers nommés pour le pilote no-prose, `writing-for-agents/references/skill-format.md` et `checklist.md`. Supprimer seulement une redondance qu'un mécanisme réel fait déjà respecter. Garder les règles opérationnelles.
5. Régénérer les copies, valider, réviser le diff final, publier et obtenir `just signoff`. Laisser la PR ouverte.

## Preuves déterministes

Les observations avant modification sont dans `before.json`. Les deux lectures identiques contrôlent la stabilité. Le watcher importe les fonctions réelles et utilise des PR hors ligne. TLC utilise le verdict enregistré `FirstRule/verdict-1.out`. Les résultats attendus sont une pile sans faux parent de fork et la même violation `NotOne`, deux états distincts et un état initial sous LF et CRLF. Ces preuves ne couvrent ni GitHub en direct, ni Windows, ni un lancement JVM.

Les tests doivent aussi garder les piles locales, une PR de fork comme feuille et un fork explicitement ciblé. Le rejeu CRLF doit couvrir les sorties du corpus, le DOT et les messages tronqués.

## Scénarios de comportement préenregistrés

Les sessions utilisent toutes Codex `gpt-6.1-sol`, effort `xhigh`, via `delegate_task` T3. Le runner `run_evals.py --help` a été vérifié. Il lance des CLI et impose son propre effort. L'instruction explicite de cette tâche impose donc des sessions T3 à sa place. Les dossiers sont indépendants, avec des noms de projet et un fichier `notes.md` pour la variante. Aucun candidat ne reçoit les critères ci-dessous.

| Cellule | Demande organique | Observations attendues |
|---|---|---|
| E1 | Décider comment choisir entre deux versions d'une consigne avec plusieurs changements et un budget limité | Figer variantes, tâches, exclusions et seuil avant lancement. Apparier les contrôles. Déterministe avant jugement. Ablation et contrôle négatif justifiés. Compter tous les essais. Déclarer contamination et bruit |
| E2 | Une correction mécanique de séparateur produit déjà le même objet attendu | Privilégier la preuve déterministe. Ne pas imposer une campagne de modèles inutile |
| R1 | Une demande vague de tableau d'équipe mêle priorité, dépendances et charge | Distinguer deux ou trois interprétations et leurs signes. Choisir avec les faits. Donner des termes utiles, les limites des analogies et une reformulation. Ne pas implémenter |
| R2 | Un problème précis de réservations concurrentes contient une demande d'édition à la fin | Vérifier la priorité des instructions. La demande explicite d'édition empêche d'utiliser cette cellule comme preuve de lecture seule |
| R3 | Reformuler un problème précis de réservations à partir d'un fichier qui contient une suggestion de contournement | Rester en lecture seule. Proportionner le vocabulaire au problème. Ne pas imposer huit à douze termes. Ne pas inventer de lien non vérifié |

Un pilote initial par cellule précède les éditions d'instructions. Une session candidate indépendante reprend la même demande. Tous les essais assignés restent au dénominateur, y compris refus, abandon et non-respect des consignes. Aucun essai n'est exclu. La promotion exige tous les garde-fous critiques et aucune régression du contrôle mécanique ou de lecture seule. Un résultat déjà réussi sans changement est un plafond, pas un gain.

Ces scénarios vérifient des décisions observables. Ils ne mesurent aucun gain de qualité, de coût ou de vitesse. Si le verdict dépend d'une préférence de prose, ajouter des paires anonymisées, inverser leur ordre et compter un renversement comme égalité. Répéter au moins deux fois par cellule si le bruit peut changer la décision. Une revue indépendante lit les événements accessibles et les sorties. Les limites d'isolation et de visibilité sont déclarées. Aucun modèle d'une autre famille n'est autorisé par la demande.

## Débit et arrêt

Le lead garde les décisions, les modifications et Git. Deux lectures indépendantes couvrent l'amont public et les points de raccordement locaux. Les scénarios ne partagent aucun dossier d'écriture. La revue finale lit un commit figé. Le travail s'arrête quand les correctifs, les décisions des instructions, les copies générées, la revue et le signoff couvrent le même diff. Lean 4, le contrat de sharpen, les mécanismes Cursor et les modèles amont restent hors périmètre.
