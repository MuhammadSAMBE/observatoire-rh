# Observatoire RH d'un Département

Projet personnel de démonstration : l'observatoire des ressources humaines d'un conseil départemental, depuis l'extraction du SIRH jusqu'aux bilans, au tableau de bord, aux études et aux cartes. La collectivité (« Département fictif ») et ses données RH sont simulées ; les données ouvertes utilisées (INSEE, IGN, Base adresse nationale, OpenStreetMap, OFGL) sont réelles et placent les sites dans l'Hérault.

Portfolio : https://MuhammadSAMBE.github.io/observatoire-rh/ (voir [DEPLOIEMENT.md](DEPLOIEMENT.md)).

## Livrables

| Livrable | Activité correspondante | Emplacement |
|---|---|---|
| Cadrage : note, planning Mermaid, jalons, fiche de demande d'étude | pilotage de projet, analyse des besoins | [cadrage/](cadrage/), [livrables/cadrage/](livrables/cadrage/) |
| Veille d'une page | veille réglementaire et statistique | [veille/](veille/), `livrables/notes/veille_absenteisme.pdf` |
| Pipeline de production, catalogue, jeu open data | production de données, données ouvertes | [src/observatoire/](src/observatoire/), [docs/catalogue.md](docs/catalogue.md), [livrables/open_data/](livrables/open_data/) |
| Infocentre dbt, correspondance avec un univers BusinessObjects | infocentre, système d'information décisionnel | [dbt/](dbt/), [docs/univers_bo.md](docs/univers_bo.md), [livrables/dbt_docs/](livrables/dbt_docs/) |
| Bilans trimestriel et annuel de l'absentéisme | bilans récurrents | [livrables/bilans/](livrables/bilans/), `livrables/notes/note_bilan_*.pdf` |
| Tableau de bord Metabase créé par l'API | tableaux de bord stratégiques | `src/observatoire/metabase.py`, [livrables/captures/](livrables/captures/) |
| Diagnostic organisationnel | diagnostics organisationnels | [livrables/diagnostic_organisationnel/](livrables/diagnostic_organisationnel/), `livrables/notes/note_diagnostic_organisationnel.pdf` |
| Étude prospective (R Shiny) | études prospectives, masse salariale | [apps/shiny_prospective/](apps/shiny_prospective/) |
| Étude d'impact (Streamlit) | études d'impact | [apps/streamlit_impact/](apps/streamlit_impact/) |
| Diagnostic territorial (PostGIS, GeoPandas, QGIS) | diagnostics, analyse spatiale | [livrables/geo/](livrables/geo/), [livrables/cartes/](livrables/cartes/) |
| Pseudonymisation, secret statistique, note RGPD | confidentialité | `src/observatoire/confidentialite.py`, [confidentialite/](confidentialite/), [tests/](tests/) |
| Synthèse de deux pages pour la direction | aide à la décision | `livrables/notes/synthese_direction.pdf` |
| Guide de passation du bilan trimestriel | appui à l'autre analyste | [passation/](passation/) |
| Portfolio Quarto | présentation | [site/](site/) |

## Architecture

```mermaid
flowchart LR
  A[Extraction SIRH simulée] --> Q[Contrôles qualité et pseudonymisation]
  B[Données ouvertes : INSEE, IGN, BAN, OFGL] --> P
  C[OpenStreetMap et OSRM] --> P
  Q --> P[(PostgreSQL et PostGIS)]
  P -->|dbt| M[(Infocentre : staging, intermédiaire, marts, diffusion)]
  M --> X[Bilans Excel et notes PDF]
  M --> D[Tableau de bord Metabase]
  M --> G[GeoPackage, projet QGIS, cartes]
  M --> O[Jeu open data]
  M -->|fichiers agrégés| S[Applications Shiny et Streamlit]
  S --> W[Portfolio Quarto]
  X --> W
  G --> W
```

## Installation

Prérequis : Docker Desktop, [uv](https://docs.astral.sh/uv/), R 4.3 ou plus (paquets `shiny`, `bslib`, `ggplot2`, `jsonlite`), Quarto 1.5 ou plus. LibreOffice est facultatif (contrôle visuel des classeurs).

```
make installer   # environnement Python 3.12 et fichier .env (clé et mots de passe aléatoires)
make tout        # base, données, infocentre, bilans, cartes, études, notes, tableau de bord, tests, site
```

`make tout` prend une dizaine de minutes. Les temps de trajet OSRM sont fournis dans `donnees/externes/` ; `make trajets` les recalcule (téléchargement d'un extrait OpenStreetMap régional chez Geofabrik).

Autres commandes : `make aide`. Les plus utiles :

| Commande | Effet |
|---|---|
| `make base` | démarre PostgreSQL et PostGIS (port 5433) et Metabase (http://localhost:3000) |
| `make bilan-trimestriel` | chaîne complète du bilan trimestriel, voir [le guide de passation](passation/guide_passation.md) |
| `make shiny` | application de prospective sur http://127.0.0.1:8502 |
| `make streamlit` | étude d'impact sur http://localhost:8501 |
| `make tests` | tests pytest (les tests de l'infocentre demandent la base) |
| `make controle` | contrôle de la typographie et du vocabulaire des fichiers rédigés |
| `make arreter` | arrête les conteneurs |

## Structure

```
apps/            applications Shiny (prospective) et Streamlit (étude d'impact), avec leurs données agrégées
cadrage/         note de cadrage, planning, jalons, fiche de demande d'étude
charte/          charte graphique (couleurs, règles d'usage, polices, gabarit des notes)
config/          paramètres (période, seuils, taux CNRACL) et organisation simulée
confidentialite/ note RGPD
dbt/             infocentre : modèles, tests, macros
docs/            méthodologie, indicateurs, dictionnaire, catalogue, univers BusinessObjects
donnees/         données ouvertes en cache et références nationales
infra/           initialisation de PostgreSQL, préparation d'OSRM, création du .env
livrables/       tout ce que produit la chaîne : classeurs, notes, cartes, GeoPackage, captures, open data
passation/       guide du bilan trimestriel
site/            portfolio Quarto
src/observatoire pipeline Python et restitutions
tests/           tests pytest
veille/          note de veille
```

## Limites

Les données RH sont simulées : les résultats illustrent une méthode, pas une situation réelle. Les effets introduits dans la simulation (allongement de la vacance, arrêts plus longs, lien entre trajet et absentéisme) sont décrits dans [docs/methodologie.md](docs/methodologie.md). Le projet QGIS est écrit directement en XML et doit encore être ouvert dans QGIS pour vérification.
