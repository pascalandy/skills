---
name: "cookbook"
id: "932572"
description: "Use only when explicitly invoked as `cookbook`. Document a procedure as YAML cookbooks with a schema and dry-run simulation."
kind: "dev"
---

Documente {{PROCEDURE}} en un ou plusieurs cookbooks YAML (.yml par défaut).

Pour cette mission uniquement, tous les agents doivent se limiter à la documentation et aux simulations sur données fictives, sans exécuter la procédure réelle. Toute exécution ultérieure requiert son propre mandat.

D’ABORD — $feel-me

En lecture seule, examine les sources, remets en question la procédure et propose des simplifications. Précise le périmètre et les livrables. Attends mon go avant de rédiger.

ENSUITE — Conception

- Décris les états, transitions, conditions et exceptions. Utilise $statechart seulement si la complexité ou les risques justifient une vérification formelle
- Avec $schema-designer, produis le YAML et son schéma de validation. Garde chaque projet autonome et réutilise ses conventions, sources et contrôles

Règles à inscrire dans le cookbook

- Comparer l’état observé à l’état désiré. Présenter une feuille de route numérotée avec les effets prévus
- Attendre mon accord complet ou partiel. Relier les numéros autorisés aux identifiants stables des étapes et respecter ce mandat à la reprise
- Distinguer prérequis obligatoires et dépendances conditionnelles sans élargir le mandat
- Consigner résultats et preuves séparément des instructions, par élément pour les lots
- Éviter les doublons. Vérifier tout résultat incertain avant de réessayer

ENSUITE — $poteto-mode

Valide le schéma, les fichiers YAML et leur lecture par le parseur du projet s’il existe.
Fais simuler par un agent indépendant sans historique de rédaction un mandat partiel, une interruption et une opération déjà réalisée.
Corrige les écarts et rejoue les vérifications touchées. Rapporte les contrôles exécutés, les résultats attendus et observés en simulation et les limites de la preuve.
