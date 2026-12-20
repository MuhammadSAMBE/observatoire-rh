# Définitions des indicateurs

Périmètre par défaut : agents sur emploi permanent (titulaires, stagiaires, contractuels sur emploi permanent). Les contractuels de remplacement ne sont comptés que dans les coûts.

Règle générale : un taux se calcule toujours comme la somme des numérateurs divisée par la somme des dénominateurs, sur le périmètre et la période voulus. On ne fait jamais la moyenne de taux mensuels ou de taux de directions. C'est pourquoi la table `agg_absenteisme_mensuel` stocke les numérateurs et les dénominateurs, et jamais de taux.

## Effectifs

| Indicateur | Formule | Remarque |
|---|---|---|
| Effectif | agents en poste le dernier jour du mois | photo : ne s'additionne pas d'un mois à l'autre |
| ETP | somme des quotités des agents en poste | un temps partiel à 80 % compte 0,8 |
| Effectif moyen | jours de présence / jours de la période | dénominateur des fréquences et des coûts par agent |
| Taux d'encadrement | agents sur un poste d'encadrement / effectif | |
| Taux de vacance | postes ouverts non pourvus / postes ouverts, au dernier jour du mois | |
| Taux de sortie sur 12 mois | sorties définitives des 12 derniers mois / effectif | mutations internes exclues |
| Âge moyen | moyenne des âges révolus au dernier jour du mois | |

## Absences

| Indicateur | Formule |
|---|---|
| Taux d'absentéisme pour raison de santé | jours calendaires d'absence pour raison de santé / jours calendaires de présence |
| Taux de maladie ordinaire | jours de maladie ordinaire / jours de présence |
| Taux compressible | jours de maladie ordinaire, d'accident de service et d'accident de trajet / jours de présence |
| Taux global avec parentalité | (jours pour raison de santé + maternité + paternité) / jours de présence |
| Fréquence | 100 × arrêts pour raison de santé débutés dans la période / effectif moyen |
| Taux d'exposition | agents ayant eu au moins un jour d'absence pour raison de santé / agents présents dans la période |
| Durée moyenne d'un arrêt | moyenne des durées des arrêts consolidés débutés dans la période |
| Part des arrêts courts | arrêts de maladie ordinaire de 7 jours ou moins / arrêts de maladie ordinaire |
| Part des arrêts de 1 à 3 jours | arrêts de maladie ordinaire de 1 à 3 jours / arrêts de maladie ordinaire |
| Jours d'absence par agent | jours pour raison de santé / effectif moyen |
| Taux de fréquence des accidents | 10⁶ × accidents de service avec arrêt / heures théoriques |
| Taux de gravité des accidents | 10³ × jours d'arrêt pour accident de service / heures théoriques |
| Coût direct estimé | Σ (coût employeur du mois / jours de présence du mois) × jours d'absence, par agent et par mois |
| Coût par agent | coût direct estimé / effectif moyen |

*Raison de santé* : maladie ordinaire, longue maladie, longue durée, grave maladie, accident de service ou du travail, accident de trajet, maladie professionnelle. La maternité et la paternité sont suivies à part.

*Arrêt consolidé* : un arrêt initial et ses prolongations qui se suivent sans interruption (au plus un jour d'écart) forment un seul arrêt. Sans cette consolidation, la fréquence serait gonflée par les prolongations et la durée moyenne sous-estimée.

*Heures théoriques* : jours de présence pondérés par la quotité / 365 × 1 607 heures.

## Indice comparatif par direction

L'indice compare le taux observé d'une direction au taux qu'elle aurait si chacune de ses catégories (A, B, C) avait le taux de l'ensemble de la collectivité (standardisation indirecte) :

taux attendu = Σ (jours de présence de la catégorie c dans la direction × taux de la collectivité pour c) / jours de présence de la direction

indice = taux observé / taux attendu

Un indice de 1,15 signifie un taux supérieur de 15 % à ce que la structure par catégorie laisse attendre. Les indices des directions de moins de 150 agents varient fortement d'une année à l'autre et ne sont pas commentés seuls.

## Masse salariale

| Indicateur | Formule |
|---|---|
| Traitement indiciaire | indice majoré × valeur du point (4,92278 euros par mois depuis juillet 2023) × quotité payée |
| Brut total | traitement indiciaire + NBI + IFSE + CIA + SFT + heures supplémentaires − retenues |
| Coût total | brut total + charges patronales |
| Charges des fonctionnaires | taux CNRACL de l'année × (traitement indiciaire + NBI) + 15,7 % du brut (autres cotisations) |
| Charges des contractuels | 42 % du brut (régime général, Ircantec et autres cotisations) |

La quotité payée suit les règles de la fonction publique : un temps partiel à 80 % est payé 6/7, à 90 % 32/35.

## Tableau de bord

Le tableau de bord se lit pour un mois de référence et un périmètre (une direction ou l'ensemble de la collectivité), choisis dans les deux filtres. La vue `diffusion.diff_tableau_bord_direction` calcule les neuf indicateurs clés pour chaque mois et chaque périmètre ; la vue `diffusion.diff_indicateurs_cles` rédige leur valeur et leur écart sur un an au format français.

| Type d'indicateur | Période |
|---|---|
| Effectif, ETP, âge moyen, part des 55 ans et plus, taux de vacance | situation au dernier jour du mois de référence |
| Taux d'absentéisme (toutes raisons de santé et maladie ordinaire), masse salariale chargée des emplois permanents, coût direct des absences | 12 mois glissants qui se terminent le mois de référence |
| Écart sur un an | valeur moins valeur douze mois plus tôt ; en points de pourcentage pour les taux (8,4 % contre 8,1 % donne +0,3 pt), en agents, ETP, années ou millions d'euros pour les autres |

Le taux d'absentéisme sur 12 mois glissants se calcule comme les autres taux : somme des jours d'absence pour raison de santé sur les 12 mois, divisée par la somme des jours de présence. À décembre, il est égal au taux annuel du bilan. La masse salariale du tableau de bord couvre les emplois permanents, comme la synthèse et la prospective : 251,2 M€ pour 2025 dans les trois documents. Les comparaisons commencent en décembre 2024, premier mois qui dispose de 12 mois glissants complets et d'une valeur N-1. Les graphiques masquent toute valeur inférieure à 5 agents.

## Prospective

| Indicateur | Formule |
|---|---|
| Taux de départ à la retraite à l'âge a | départs à la retraite dans les 12 mois des agents ayant a ans au début de la fenêtre / agents de a ans, sur deux fenêtres (septembre 2024 et septembre 2025) |
| Départs projetés l'année k | Σ par âge (agents restants × taux de départ à l'âge atteint) ; départ certain à 66 ans |
| Effet de noria | départs remplacés × coût moyen × écart de coût entre partant et remplaçant |
| Effet CNRACL | (taux de l'année − taux de l'année précédente) × traitement indiciaire des fonctionnaires |
