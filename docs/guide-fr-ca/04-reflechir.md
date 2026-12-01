# Réfléchir avant de décider

`feel-me` aligne l'agent sur une tâche à exécuter. Les outils suivants t'aident à déposer tes idées ou à examiner une décision avant de t'engager.

## Dépose tes idées avec `brainstorm`

```text
brainstorm
```

Envoie ensuite tes idées en vrac, un message à la fois. L'agent écoute et répond "ok", sans analyser ni proposer. Quand tout est déposé, demande la suite, comme un `feel-me` sur ce que tu viens d'écrire.

## Mets un plan à l'épreuve avec `grilling`

```text
grilling. Mets à l'épreuve mon plan d'ouvrir une deuxième succursale au printemps.
```

L'agent t'interroge par rondes. Chaque ronde contient les questions auxquelles tu peux répondre maintenant, chacune avec sa réponse recommandée. L'entrevue se termine quand aucune décision n'a été laissée de côté.

## Confronte une opinion avec `andy-mode ; sparring`

```text
andy-mode ; sparring. Toutes les PME ont besoin de leur propre appli.
```

Un partenaire d'entraînement qui ne flatte pas. L'agent dit s'il est d'accord et à quel point il en est sûr, sépare les faits des suppositions, puis nomme tes hypothèses cachées et ce qui le ferait changer d'avis. Il ne cède qu'à un meilleur argument.

## Démêle une décision avec `andy-mode ; think`

```text
andy-mode ; think. Est-ce que j'embauche un junior ou un senior comme premier employé?
```

L'agent cherche l'incertitude qui ferait basculer ta décision, puis choisit une seule méthode pour la réduire. Tu obtiens une vue nette plutôt qu'un inventaire d'angles.

## Cherche des faits sur le web avec `search-online`

```text
search-online Comment les boulangeries de Montréal fixent-elles le prix des gâteaux sur mesure?
```

L'agent cherche sur le web et donne la source de chaque fait. Ouvre au moins une source.

**Prérequis :** les quatre niveaux de l'échelle demandent T3 Code avec les modèles Codex et Pi, et les clés Tavily, Firecrawl et Exa. Quand l'agent épuise les niveaux sans réponse, il rapporte l'échec.

**Piège :** confondre `feel-me` et `grilling`. `feel-me` mène à une exécution. `grilling` éprouve une idée, sans rien exécuter.

Suite : [Écrire et réviser](./05-ecrire.md).
