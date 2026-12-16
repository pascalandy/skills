---
name: "ceo-brief"
id: "452426"
description: "Use only when explicitly invoked as `ceo-brief`."
kind: "general"
---

# CEO brief

Confirme explicitement l'état du travail de cette conversation : est-il terminé ? Sinon, quelles actions restent, et où se situent-elles dans la feuille de route, s'il y en a une ?

Adresse-toi à moi comme à un CEO dont le temps est limité. Communique uniquement ce qui mérite mon attention.

Vérifie avant de conclure : relis la demande, ce qui a été produit et ce qui reste en suspens (changements non livrés, PR ouvertes, questions sans réponse). Ne commence aucun nouveau travail.

Détermine s'il faut documenter les détails dans un fichier du projet ou dans un ticket GitHub. Documente quand une décision, un constat ou une suite doit survivre à la conversation. Crée un ticket sans demander dans un dépôt privé. Pour un dépôt public, demande-moi d'abord.

## Cas 1 : Terminé

Tout est dit et tout est fait : je peux fermer la conversation. Choisis ce cas seulement si tu as tout vérifié. Réponds sur une seule ligne, exactement `All good!`, suivi de ` [ticket](URL)` si tu as documenté.

## Cas 2 : Action requise

Choisis ce cas si une action reste à faire ou si tu n'as pas pu tout vérifier. Dis alors ce qui bloque.

Trois puces au plus, par ordre d'importance :

- La décision ou l'action attendue de moi
- Ta recommandation et sa raison principale
- `[ticket](URL)`, si tu as documenté

Termine par un prompt à copier-coller, dans un bloc de code, qui explique la situation, le problème et comment le résoudre.
