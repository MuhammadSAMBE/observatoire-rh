# Catalogue des données

Généré depuis `docs/catalogue.yml` par `make etudes`. Chaque jeu est décrit selon les champs usuels du profil DCAT-AP (titre, description, producteur, couverture, fréquence, licence, niveau d'accès).


## Extraction mensuelle du SIRH (simulée)

Agents, postes, affectations, absences et éléments de paie du Département fictif, du 1er janvier 2023 au 30 septembre 2026. Données générées par simulation (graine 34) puis pseudonymisées par HMAC-SHA256. L'extraction nominative n'est jamais versionnée.

| Champ | Valeur |
|---|---|
| Identifiant | sirh-extraction |
| Producteur | Service Études et Données (DGA RH), Département fictif |
| Source | src/observatoire/simulation.py |
| Emplacement | schéma PostgreSQL brut, tables agents, postes, affectations, absences, remunerations |
| Couverture temporelle | 2023-01-01 au 2026-09-30 |
| Couverture spatiale | Département fictif implanté dans l'Hérault |
| Frequence | mensuelle |
| Licence | usage interne, données à caractère personnel pseudonymisées |
| Acces | restreint (service Études et Données) |
| Contact | service Études et Données |

## Anomalies détectées par le contrôle qualité

Résultat des 18 règles de contrôle (schémas pandera et règles métier). Les lignes bloquantes sont écartées du staging dbt ; les autres sont signalées.

| Champ | Valeur |
|---|---|
| Identifiant | qualite-anomalies |
| Producteur | Service Études et Données |
| Source | src/observatoire/qualite.py |
| Emplacement | schéma qualite, table anomalies ; livrables/qualite/anomalies.xlsx |
| Frequence | à chaque chargement |
| Licence | usage interne |
| Acces | restreint |

## Infocentre RH (modèle en étoile)

Dimensions (mois, direction, site, poste, motif, commune, agent) et faits (effectifs, mouvements, postes, arrêts, absences, rémunérations) produits par dbt. Documentation détaillée dans livrables/dbt_docs.

| Champ | Valeur |
|---|---|
| Identifiant | infocentre-marts |
| Producteur | Service Études et Données |
| Source | dbt/models |
| Emplacement | schémas staging, intermediaire, marts |
| Couverture temporelle | 2023-01 à 2026-09 |
| Frequence | mensuelle |
| Licence | usage interne |
| Acces | restreint (directions sur demande, via le tableau de bord) |

## Vues de diffusion agrégées

Indicateurs mensuels, absentéisme annuel par direction, sites et communes de résidence. Secret statistique appliqué (aucune cellule sous 5 agents). Seules ces vues sont exposées dans Metabase.

| Champ | Valeur |
|---|---|
| Identifiant | diffusion |
| Producteur | Service Études et Données |
| Source | dbt/models/diffusion |
| Emplacement | schéma diffusion |
| Frequence | mensuelle |
| Licence | diffusion interne |
| Acces | directions et élus |

## Absentéisme trimestriel par direction et catégorie

Jeu agrégé publiable, accompagné d'un schéma Table Schema validé avec frictionless. Cellules de moins de 5 agents masquées avec secret secondaire.

| Champ | Valeur |
|---|---|
| Identifiant | donnees-ouvertes-absenteisme |
| Producteur | Service Études et Données |
| Source | src/observatoire/exports.py |
| Emplacement | livrables/open_data/absenteisme_trimestriel_direction_categorie.csv et schema.json |
| Couverture temporelle | 2023T1 à 2026T3 |
| Frequence | trimestrielle |
| Licence | Licence Ouverte Etalab 2.0 |
| Acces | public |

## Communes et EPCI de l'Hérault

Contours, centres et populations légales des 341 communes et 17 EPCI.

| Champ | Valeur |
|---|---|
| Identifiant | geo-communes |
| Producteur | IGN et INSEE, via geo.api.gouv.fr |
| Source | https://geo.api.gouv.fr |
| Emplacement | donnees/externes/referentiel_geographique.gpkg ; schéma referentiel |
| Couverture spatiale | département de l'Hérault (34) |
| Frequence | annuelle |
| Licence | Licence Ouverte Etalab 2.0 |
| Acces | public |

## Cantons de l'Hérault

Contours des 25 cantons (ADMIN EXPRESS COG CARTO).

| Champ | Valeur |
|---|---|
| Identifiant | geo-cantons |
| Producteur | IGN |
| Source | https://data.geopf.fr/wfs/ows |
| Emplacement | donnees/externes/referentiel_geographique.gpkg |
| Frequence | annuelle |
| Licence | Licence Ouverte Etalab 2.0 |
| Acces | public |

## Grille communale de densité à 7 niveaux (2024)

Niveau de densité de chaque commune, utilisé pour qualifier la résidence des agents.

| Champ | Valeur |
|---|---|
| Identifiant | insee-densite |
| Producteur | INSEE |
| Source | https://www.insee.fr/fr/statistiques/fichier/6439600/grille_densite_7_niveaux_2024.xlsx |
| Emplacement | donnees/externes/densite_communes_insee_2024.csv |
| Frequence | annuelle |
| Licence | Licence Ouverte Etalab 2.0 |
| Acces | public |

## Frais de personnel des départements (comptes consolidés)

Frais de personnel et dépenses de fonctionnement des départements de 2019 à 2025, utilisés pour situer le poids du chapitre 012.

| Champ | Valeur |
|---|---|
| Identifiant | ofgl-frais-personnel |
| Producteur | Observatoire des finances et de la gestion publique locales (OFGL) |
| Source | https://data.ofgl.fr |
| Emplacement | donnees/externes/ofgl_frais_personnel_departements.csv |
| Couverture temporelle | 2019 à 2025 |
| Frequence | annuelle |
| Licence | Licence Ouverte Etalab 2.0 |
| Acces | public |

## Géocodage des sites et collèges

Coordonnées des 32 sites, des collèges et des 4 sites candidats, avec le score de géocodage.

| Champ | Valeur |
|---|---|
| Identifiant | ban-sites |
| Producteur | Base adresse nationale, via la Géoplateforme |
| Source | https://data.geopf.fr/geocodage/search |
| Emplacement | donnees/externes/sites_geocodes.csv |
| Licence | Licence Ouverte Etalab 2.0 |
| Acces | public |

## Temps de trajet routier communes vers sites

Matrice des durées et distances en voiture entre le centre de chaque commune et chaque site (30 690 couples), calculée par OSRM sur un extrait OpenStreetMap. Heures creuses, sans congestion.

| Champ | Valeur |
|---|---|
| Identifiant | osrm-trajets |
| Producteur | Service Études et Données, à partir d'OpenStreetMap |
| Source | src/observatoire/trajets.py |
| Emplacement | donnees/externes/temps_trajet_communes_sites.csv |
| Licence | ODbL (données OpenStreetMap) |
| Acces | public |

## Références nationales sur l'absentéisme

Chiffres publiés par Relyens et la DGAFP, avec leur périmètre et leur lien, utilisés pour situer les résultats.

| Champ | Valeur |
|---|---|
| Identifiant | references-nationales |
| Producteur | Service Études et Données |
| Source | donnees/references/references_nationales.csv |
| Emplacement | schéma referentiel, table references_nationales |
| Frequence | annuelle |
| Licence | selon la source |
| Acces | public |
