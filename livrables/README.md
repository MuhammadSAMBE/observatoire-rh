# Livrables produits

Tout ce dossier est régénéré par `make tout`. Ne rien y modifier à la main.

| Dossier | Contenu | Produit par |
|---|---|---|
| `bilans/` | classeurs Excel des bilans annuel 2025 et du troisième trimestre 2026, résumés JSON | `make bilans` |
| `notes/` | notes PDF : bilans, synthèse, diagnostic organisationnel, veille, RGPD, passation | `make notes` |
| `cadrage/` | note de cadrage et fiche de demande d'étude en PDF | `make notes` |
| `qualite/` | rapport de qualité HTML et classeur des anomalies | `make donnees` |
| `dbt_docs/` | documentation statique de l'infocentre | `make infocentre` |
| `captures/` | captures du tableau de bord Metabase, vue d'ensemble et vue filtrée (`make tableau-de-bord`), de la carte interactive (`make territoire`) et des deux applications (`outils/capturer_applications.py`, applications lancées) | |
| `geo/` | GeoPackage, projet QGIS avec deux mises en page A4, styles QML, synthèse par territoire | `make territoire` |
| `cartes/` | cartes PNG et carte interactive | `make territoire` |
| `diagnostic_organisationnel/` | classeur et CSV par direction et par site | `make etudes` |
| `open_data/` | jeu agrégé publiable et son schéma Table Schema | `make etudes` |
