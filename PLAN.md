# Plan de travail : Observatoire RH d'un Département

Projet portfolio construit pour la candidature au poste d'analyste de données de la DGA RH (service Études et Données). Les données RH sont simulées, la collectivité est fictive (« Département fictif »), les sites sont placés dans l'Hérault et les données ouvertes utilisées sont réelles.

## Principes

- Une seule source de vérité : la base PostgreSQL/PostGIS alimentée par le pipeline, transformée par dbt. Tous les livrables (Excel, notes, cartes, applications) sont produits depuis la base.
- Reproductibilité : graine aléatoire fixe, `make tout` reconstruit l'ensemble.
- Secret statistique : aucun résultat publié pour un groupe de moins de 5 agents.
- Charte unique (`charte/charte.yml`) : prune dominant, vert d'eau secondaire, vert anis d'appoint, gris neutres, police Source Sans 3 (Arial dans Excel).
- Période couverte : 1er janvier 2023 au 30 septembre 2026 (15 trimestres). Bilan annuel 2025, bilan trimestriel T3 2026.

## Étapes, livrables et critères de fin

Ordre de traitement : livrables prioritaires 1, 3, 4, 5, 6, 10, 12, 14, puis 2, 7, 8, 9, 11, 13.

| Étape | Livrable | Activité de l'offre | Critère de fin |
|---|---|---|---|
| 0 | Socle : dépôt, `pyproject.toml`, `docker-compose.yml`, Makefile, charte | Toutes | `make base` démarre PostGIS et Metabase |
| 1 | Cadrage : note, Gantt Mermaid, jalons, fiche demande d'étude | Pilotage de projet, analyse des besoins | Fichiers dans `cadrage/`, PDF de la note généré |
| 2 | Production de données : extraction open data, simulation, contrôles qualité, chargement, catalogue, export open data | Producteur de données, open data, bases externes | `make donnees` sans erreur, rapport d'anomalies, CSV + schéma validés |
| 3 | Infocentre : modèle en étoile, dbt (staging, intermédiaire, marts), tests, documentation, note univers BO | Infocentre, expert BO univers RH, SID | `dbt build` vert, `dbt docs` généré |
| 4 | Bilans d'absentéisme : classeur Excel trimestriel et annuel, notes de 2 pages | Bilans trimestriels et annuels | Classeurs ouverts sans erreur, graphiques natifs, PDF de 2 pages |
| 5 | Tableau de bord stratégique Metabase créé par l'API, captures | Tableaux de bord stratégiques | Script idempotent, captures PNG |
| 6 | Diagnostic territorial : PostGIS, GeoPandas, GeoPackage, projet QGIS | Diagnostics, valeur géomatique | `.gpkg` et `.qgz` ouvrables, cartes PNG |
| 7 | Synthèse pour la direction (2 pages) | Aide à la décision, propositions d'évolution | PDF de 2 pages |
| 8 | Portfolio Quarto, préparation du déploiement, DEPLOIEMENT.md | Toutes | `quarto render` sans erreur, workflow GitHub Pages |
| 9 | Veille (1 page, sources réelles) | Champ de veille | PDF d'une page |
| 10 | Diagnostic organisationnel | Diagnostics organisationnels | Note et graphiques par direction et site |
| 11 | Étude prospective R Shiny | Études prospectives | Application lancée en local, prête pour Posit Connect Cloud |
| 12 | Étude d'impact Streamlit (télétravail, déménagement, trajets) | Études d'impact, projets transversaux | Application lancée en local, temps OSRM précalculés |
| 13 | Confidentialité : pseudonymisation, secret statistique, note RGPD | Sens de la confidentialité | Tests pytest sur le secret statistique |
| 14 | Guide de passation | Renfort de l'autre analyste | Guide pas à pas testé en suivant les commandes |
| 15 | Documentation : README, README par module, `docs/`, EXPLICATIONS.md | Toutes | Liens valides |
| 16 | Relecture « anti-traces », relecture recruteur, AMELIORATIONS.md | Toutes | Script de contrôle typographique sans alerte |

## Choix techniques arrêtés

- Python 3.12 géré par uv (Python 3.15 du système trop récent pour dbt et GeoPandas).
- PostgreSQL 17 + PostGIS 3.5 et Metabase dans Docker. Le PostgreSQL de Homebrew n'est pas utilisé.
- pandera pour les contrôles qualité (plus léger que Great Expectations, schémas lisibles en Python).
- OSRM dans Docker sur un extrait OpenStreetMap de l'Hérault, matrice commune vers site précalculée pour que l'application Streamlit fonctionne sans serveur de calcul.
- Notes PDF produites par Quarto au format Typst (pas besoin de LaTeX).
- Les applications publiées lisent des fichiers agrégés, jamais la base ni des données individuelles.

## Risques suivis

- Images Docker non disponibles en arm64 : repli sur émulation ou image alternative.
- Services en ligne (API BAN, Géoplateforme IGN, OFGL) indisponibles : données mises en cache dans `donnees/externes/` et versionnées.
- Temps de calcul OSRM : extrait limité à l'Hérault et à une bande de 10 km.
