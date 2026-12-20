# Paquet `observatoire`

Chaque module se lance avec `uv run python -m observatoire.<module>`. Les paramètres viennent de `config/parametres.yml` et `config/organisation.yml`, la connexion à la base du fichier `.env`.

| Module | Rôle |
|---|---|
| `pipeline` | enchaîne extraction, simulation, anomalies, pseudonymisation, contrôle et chargement (`--sans-regeneration` pour recharger sans resimuler) |
| `extraction` | données ouvertes (geo.api.gouv.fr, Géoplateforme IGN, INSEE, OFGL) et géocodage BAN, avec cache dans `donnees/externes` |
| `trajets` | matrice des temps de trajet par OSRM, repli à vol d'oiseau si le serveur ne répond pas |
| `simulation` | extraction SIRH simulée : postes, agents, mouvements, absences, paie |
| `anomalies` | injection d'erreurs de saisie pour éprouver les contrôles |
| `confidentialite` | pseudonymisation HMAC, minimisation, secret statistique primaire et secondaire |
| `qualite` | 18 règles de contrôle (pandera et règles métier) |
| `chargement` | chargement par COPY dans PostgreSQL et PostGIS |
| `rapport_qualite` | rapport HTML et classeur des anomalies |
| `indicateurs` | calcul des indicateurs d'absentéisme depuis l'infocentre |
| `excel` | mise en forme commune des classeurs : tableaux et graphiques numérotés, source et note de lecture |
| `bilans` | classeurs Excel des bilans (openpyxl, graphiques natifs) |
| `notes_rendu` | rendu Markdown vers PDF par Quarto et Typst, avec la charte |
| `notes_bilans`, `notes_synthese`, `notes_diagnostic`, `notes_documents` | notes PDF ; `notes` les produit toutes |
| `metabase` | tableau de bord créé par l'API de Metabase et captures Playwright |
| `territoire`, `projet_qgis` | diagnostic territorial : couches PostGIS, cartes, GeoPackage, projet QGIS |
| `exports` | jeu open data et schéma, catalogue, données des applications, diagnostic organisationnel |
| `prospective` | projection des départs et de la masse salariale (même méthode que l'application Shiny) |
| `documentation` | dictionnaire des données |
| `publication` | copie des vues de diffusion vers une base hébergée |
| `charte`, `config`, `base` | lecture de charte/charte.yml, style des graphiques et fichiers dérivés ; chemins et paramètres ; accès à la base |
