# Méthodologie

## Chaîne de production

| Étape | Module | Résultat |
|---|---|---|
| Extraction des données ouvertes | `observatoire.extraction` | communes, EPCI, cantons, densité, OFGL, géocodage des sites (mis en cache dans `donnees/externes`) |
| Temps de trajet | `observatoire.trajets` | matrice OSRM commune vers site |
| Simulation de l'extraction SIRH | `observatoire.simulation` | agents, postes, affectations, absences, paie |
| Injection d'anomalies | `observatoire.anomalies` | erreurs de saisie réalistes, pour tester les contrôles |
| Pseudonymisation | `observatoire.confidentialite` | matricule remplacé, nom et prénom supprimés, naissance au mois |
| Contrôle qualité | `observatoire.qualite` | 18 règles, table `qualite.anomalies`, rapport HTML et classeur |
| Chargement | `observatoire.chargement` | schémas `brut`, `referentiel`, `qualite` |
| Transformation | `dbt/` | schémas `staging`, `intermediaire`, `marts`, `diffusion` |
| Restitutions | `observatoire.bilans`, `notes`, `metabase`, `territoire`, `exports` | classeurs, notes, tableau de bord, cartes, jeux agrégés |

## Simulation

La simulation produit une collectivité plausible, pas une copie d'une collectivité réelle. Graine aléatoire : 34. Période : 1er janvier 2023 au 30 septembre 2026.

*Organisation.* 15 directions regroupées en 5 DGA, environ 5 840 postes budgétaires, 32 sites et 54 collèges répartis dans six territoires d'action construits à partir des EPCI de l'Hérault. Chaque direction a une liste de métiers (catégorie, filière, grade, part, encadrement), décrite dans `config/organisation.yml`.

*Agents.* Âges initiaux tirés selon une loi bêta (moyenne voisine de 47 ans), puis éclaircis au-delà de 62 ans et 9 mois pour représenter les départs déjà intervenus. Résidence tirée selon la population des communes et le temps de trajet vers le site, les agents de catégorie C habitant plus près. Télétravail de 0 à 2 jours par semaine pour les métiers éligibles.

*Mouvements.* Départs à la retraite selon un taux croissant à partir de l'âge d'ouverture des droits, départ certain à 67 ans ; mutations, démissions, disponibilités et fins de contrat selon des taux annuels par statut ; vacance des postes selon une durée médiane par catégorie (A : 8 mois, B : 6, C : 4, médecins : 14), allongée de moitié à partir de 2025 pour représenter une régulation de la masse salariale.

*Absences.* Maladie ordinaire selon un processus de Poisson dont l'intensité dépend de l'âge, du sexe, de la catégorie, de la filière, de la saison, du télétravail, du temps de trajet, du site et d'une fragilité propre à chaque agent ; classes de durée calées pour qu'un peu plus de la moitié des arrêts dure 7 jours ou moins. Stock de congés de longue maladie en cours au 1er janvier 2023, entrées en longue maladie, accidents de service (plus fréquents pour les agents d'exploitation des routes et les agents de catégorie C des collèges), accidents de trajet, maladies professionnelles, maternité et paternité. Les arrêts sont découpés en arrêt initial et prolongations, avec une date de saisie qui peut être tardive.

*Paie.* Traitement indiciaire selon les grilles, NBI, IFSE selon la catégorie, CIA en novembre, SFT, heures supplémentaires l'hiver dans les routes, retenues pour absence (jour de carence, 90 % des trois premiers mois de maladie ordinaire depuis mars 2025, demi-traitement au-delà), charges patronales selon le statut et le taux CNRACL de l'année.

*Effets volontaires.* Allongement de la vacance à partir de 2025, arrêts moins fréquents mais plus longs, effet du temps de trajet sur la maladie ordinaire et les accidents de trajet. Ces effets sont des hypothèses de simulation : les analyses qui les retrouvent montrent que la chaîne fonctionne, pas que ces effets existent.

## Contrôles qualité

| Règle | Table | Contrôle | Gravité |
|---|---|---|---|
| R01 | agents | identifiant en double | bloquante |
| R02 | agents | sexe absent ou non conforme | bloquante |
| R03 | agents | âge incohérent | bloquante |
| R04 | agents | commune de résidence hors référentiel | avertissement |
| R10 | affectations | poste inconnu | bloquante |
| R11 | affectations | fin antérieure au début | bloquante |
| R12 | affectations | statut ou quotité non conforme | bloquante |
| R13 | affectations | agent inconnu | bloquante |
| R20 | absences | motif inconnu | bloquante |
| R21 | absences | fin antérieure au début | bloquante |
| R22 | absences | ligne en double | bloquante |
| R23 | absences | absence hors période d'affectation | bloquante |
| R24 | absences | chevauchement avec une autre absence | bloquante |
| R25 | absences | maternité saisie pour un homme | bloquante |
| R26 | absences | saisie plus de 30 jours après le début | avertissement |
| R30 | rémunérations | indice majoré hors grille | bloquante |
| R31 | rémunérations | brut négatif | bloquante |
| R32 | rémunérations | agent inconnu | bloquante |

Les schémas pandera vérifient en plus les types et les valeurs admises de chaque colonne. Les lignes bloquantes sont écartées dans le staging dbt par anti-jointure sur `qualite.anomalies` : elles restent visibles dans le rapport et peuvent être corrigées à la source.

## Infocentre

*Staging.* Typage, renommage, écart des lignes bloquantes, indicateur d'emploi permanent.

*Intermédiaire.* Calendrier mensuel ; présence mensuelle par affectation (jours calendaires communs entre l'affectation et le mois) ; consolidation des arrêts en épisodes par la méthode des îlots (un nouvel épisode commence quand l'écart avec la fin du précédent dépasse un jour) ; découpage des arrêts par mois.

*Marts.* Modèle en étoile : dimensions mois, direction, site, poste, motif, commune, agent ; faits effectifs mensuels, mouvements, postes mensuels, arrêts, absences mensuelles, rémunérations mensuelles ; agrégats absentéisme et masse salariale.

*Diffusion.* Vues agrégées avec secret statistique, seules exposées au tableau de bord.

*Tests.* 73 tests dbt : génériques (unicité, non-nullité, relations, valeurs admises, valeurs positives, bornes), et singuliers (absences inférieures à la présence, absence de chevauchement après consolidation, secret statistique, cohérence entre effectifs et paie). 66 tests pytest complètent l'ensemble (pseudonymisation, secret, arrondi, schéma open data, projection, concordance des implémentations Python et R, charte, préparation du déploiement des applications, chiffres et graphiques de l'accueil du site).

## Diagnostic territorial

Les temps de trajet sont calculés par OSRM (profil voiture) sur un extrait OpenStreetMap de l'Hérault, du centre de chaque commune vers chaque site : 30 690 couples. Les sites et collèges sont géocodés par la Base adresse nationale ; quand le score est inférieur à 0,5, le centre de la commune est retenu. Les cartes communales ne montrent que les communes d'au moins 5 agents résidents ; les flux domicile-travail, que les couples commune-site d'au moins 5 agents.

## Secret statistique

Seuil : 5 agents. Secret primaire : toute cellule calculée sur moins de 5 agents est masquée. Secret secondaire : dans un groupe (par exemple une direction), si une seule cellule est masquée, la plus petite cellule restante l'est aussi. Fichiers des applications : effectifs arrondis aléatoirement à un multiple de 5 (arrondi non biaisé), cellules de cohortes d'âge fusionnées avec l'âge voisin jusqu'à atteindre le seuil.
