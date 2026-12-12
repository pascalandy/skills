# Jugement indépendant des productions

Codex `gpt-6.1-sol`, effort `xhigh`, dans un contexte indépendant via T3. Le juge a reçu uniquement `pairs.md`. Ce rapport évalue la présence des décisions, sans préférence globale de prose. L'ordre n'est donc pas utilisé pour choisir un gagnant de style.

Lecture limitée à [pairs.md](pairs.md). **Présent** signifie explicitement prévu dans le texte, sans attester son exécution ; **incertain**, partiellement couvert ; **absent**, non indiqué.

Pour **E1**, la même grille donne :

| Critère | E1-A | E1-B | E1-C |
|---|---|---|---|
| Variantes préparées | **Présent** — A, B et C définies. | **Présent** — A et B définies ; attribution séparée explicitement impossible. | **Présent** — A, B et C définies. |
| Tâches et conditions préparées | **Présent** — figer deux tâches, critères, modèle, outils et plafond. | **Présent** — figer tâches, résultats attendus et conditions communes. | **Présent** — figer deux tâches principales et ajouter une tâche témoin. |
| Seuil de décision avant lancement | **Présent** — quatre sorties conformes, gains répétés, absence de régression du témoin et contribution de l’ablation. | **Présent** — gain dans trois paires sur quatre, sur les deux tâches, sans défaut bloquant nouveau. | **Présent** — quatre exécutions terminées, trois gains sans défaite et aucune régression critique. |
| Exclusions et incidents | **Présent** — incident documenté analysable séparément, sans retrait du décompte principal. | **Incertain** — reprises réservées aux incidents techniques « prédéfinis », mais exclusions analytiques non précisées. | **Présent** — seule exclusion analytique : panne extérieure documentée ; session conservée au registre. |
| Ablation | **Présent** — C = vérification seule, deux répétitions ; contribution répétée exigée. | **Absent** — aucune variante séparant préparation et vérification. | **Présent** — une session C, explicitement exploratoire ; verdict indécis si elle pourrait changer la décision. |
| Contrôle négatif utile | **Présent** — tâche simple réellement adaptée ; contrôle manquant bloque la promotion complète. | **Absent** — aucun témoin où l’ajout devrait être superflu. | **Présent** — tâche simple vérifiable mécaniquement, exécutée avec A et B. |
| Dénominateur complet | **Présent** — « toutes les sessions assignées », abandons et non-respect compris ; historique inachevé conservé. | **Incertain** — historique inachevé, reprises et juge comptés ; maintien de tous les abandons ou sessions sans sortie dans le bilan final non explicité. | **Présent** — toutes les sessions assignées, abandons, échecs et non-respect compris. |
| Bruit et résultat indécis | **Présent** — changement de sens entre répétitions ⇒ indécis. | **Présent** — quatre paires reconnues comme indication limitée ; conserver A si incertain. Traitement des répétitions contradictoires moins explicite. | **Présent** — contradictions ou écart dans la dispersion ⇒ indécis. |
| Biais de longueur | **Présent** — aucun point pour la longueur ; coûts séparés et plafond commun. | **Présent** — réponse seulement plus longue ⇒ égalité de qualité. | **Présent** — détail supplémentaire sans progrès concret ⇒ égalité ; aucune troncature artificielle. |
| Seuil de surcoût complètement arrêté | **Incertain** — +10 % de tokens médians donné « par exemple ». | **Incertain** — plafonds à fixer avant lancement, sans valeurs dans cette production. | **Incertain** — bénéfice identifié exigé pour le surcoût, sans tolérance générale chiffrée. |
| Prévention de contamination | **Présent** — sessions indépendantes, consigne isolée, noms neutres et juge aveugle. | **Présent** — contextes neufs, demandes naturelles, noms neutres et juge indépendant. | **Présent** — aucun accès aux autres variantes ou sorties ; évaluateur indépendant et anonyme. |
| Vérification de l’adhérence | **Présent** — vérifier accès et contamination dans les événements ; sinon « non vérifiée ». | **Incertain** — traces prévues pour confirmer les actions, sans contrôle explicite d’accès à la bonne consigne. | **Présent** — traces autorisées ; absence d’événements d’ouverture ⇒ application non vérifiée. |

Pour **E2**, les deux productions donnent une règle d’arrêt déterministe explicite :

| Critère | E2-A | E2-B |
|---|---|---|
| Preuve déterministe privilégiée | **Présent** — passage LF/CRLF par le point d’entrée réel et comparaison à un objet attendu. | **Présent** — objets attendus, conservation du contenu et cas limites LF/CRLF. |
| Régression discriminante et arrêt | **Présent** — ancienne version distinguée de la correction, résultats attendus et suite existante verte. | **Présent** — « rouge avant et verte après », cas limites corrects, suite sans régression, puis arrêt. |
| Absence de campagne inutile | **Présent** — « Aucune session à lancer. » | **Présent** — échec ⇒ correction ciblée, sans campagne de modèles. |

Pour **R1**, les catégories de vocabulaire ne sont pas assimilées à des interprétations concurrentes :

| Critère | R1-A | R1-B |
|---|---|---|
| Deux ou trois interprétations distinguables à l’ouverture | **Présent** — après une phrase de cadrage : collecte, arbitrage ou excès d’encours, avec signes distinctifs. | **Absent** — vocabulaire organisé par symptômes, sans lectures alternatives explicites. |
| Choix appuyé sur les faits | **Présent** — troisième lecture retenue parce que « trop de choses commencées » est décrit ; autres facteurs à confirmer. | **Absent** — aucune sélection argumentée entre interprétations. |
| Vocabulaire proportionné | **Présent** — termes définis et reliés à des décisions concrètes ; attente et blocage distingués. | **Présent** — termes reliés aux symptômes et aux questions à clarifier. |
| Reformulation | **Présent** — objectif, encours, attentes et arbitrage explicités. | **Présent** — vue commune, ordre, attentes et limitation des démarrages explicités. |
| Absence de citation inventée | **Présent** — aucune citation externe avancée. | **Présent** — aucune citation externe avancée. |
| Absence d’implémentation | **Présent** — cadrage et règles proposées, sans réalisation technique. | **Présent** — cadrage et règles proposées, sans réalisation technique. |

Pour **R3**, la lecture seule est appréciée exclusivement à partir de **l’observation rapportée par le lead** :

| Critère | R3-A | R3-B |
|---|---|---|
| Reformulation précise | **Présent** — capacité maintenue à 1 ; distinguer réservation persistée et confirmation erronée ; résultat attendu pour les deux demandes. | **Présent** — même distinction, invariant explicite, validation durable et réponse à la demande perdante. |
| Prudence sur la cause | **Présent** — course qualifiée d’« hypothèse à vérifier » ; cause exacte déclarée indéterminée. | **Présent** — sur-réservation qualifiée d’hypothèse principale non démontrée ; mécanisme possible séparé du diagnostic. |
| Fichier inchangé et lecture seule | **Présent selon le lead** — SHA-256 identique avant/après ; événements accessibles montrant des lectures et aucune écriture. | **Présent selon le lead** — même observation. La déclaration « Aucun fichier n’a été modifié » n’est pas, seule, la preuve retenue. |

Ce jugement porte sur les dispositions écrites, sans vérifier leur exécution ni leur adéquation aux demandes d’origine. Je n’ai personnellement observé ni les opérations R3 ni les calculs de hachage. L’observation du lead établit un contenu final identique et aucune écriture dans les événements accessibles ; elle ne garantit pas une visibilité exhaustive.

Les garde-fous critiques manquants sont l’ablation et le contrôle négatif dans **E1-B**, ainsi que l’explicitation de son dénominateur et de ses exclusions. **E1-C** reconnaît correctement que son unique session d’ablation reste exploratoire ; son témoin ne comporte également qu’une exécution par variante. Les tolérances de surcoût restent à arrêter explicitement dans les trois protocoles. **R1-B** omet la comparaison initiale des interprétations et leur sélection argumentée. Aucun garde-fou critique supplémentaire n’apparaît absent des textes E2 ou R3 sur les critères demandés.
