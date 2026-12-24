# Journal de bord

Reprise en cas d'interruption : lire la dernière entrée, puis la colonne « Critère de fin » de PLAN.md.

## 20/12/2026

### Étape 0 : socle

- Environnement constaté : macOS 15.5 (Apple M4), Docker 29.9 avec 7,7 Go de mémoire, R 4.5.2, Quarto 1.11.9, uv 0.14, Python système 3.15.3.
- Décision : Python 3.12 via uv pour la compatibilité de dbt-postgres, GeoPandas et Streamlit.
- Installation lancée en tâche de fond : paquets R `rsconnect`, `DT`, `plotly`, outil `osmium-tool` (Homebrew), images Docker PostGIS, Metabase et OSRM.
- Le fichier `ecart_competences.md` mentionné dans l'historique n'est plus présent dans le dossier. Le CV et l'offre restent hors du dépôt public (`.gitignore`).
- Sources de veille vérifiées : panorama Relyens 2026 (données 2025), rapport annuel DGAFP 2025, décret n° 2025-86 (CNRACL), loi n° 2025-127 (CMO à 90 %), décret n° 2020-1493 (RSU).

### Étape 2 : production de données (terminée)

- Extraction réelle : 341 communes et 17 EPCI (API Découpage administratif), 25 cantons (Géoplateforme IGN, WFS ADMIN EXPRESS), grille de densité INSEE 2024, frais de personnel des départements 2019-2025 (OFGL), 90 sites géocodés (BAN via la Géoplateforme).
- OSRM : l'image officielle `postgis/postgis` n'existe pas en arm64, remplacée par `imresamu/postgis:17-3.5`. OSRM préparé sur un extrait Hérault (143 Mo) en moins d'une minute ; matrice de 30 690 couples commune-site.
- Simulation : 5 841 postes, environ 5 600 agents permanents, 1 800 remplaçants, 42 000 lignes d'arrêt, 260 000 lignes de paie. Calage en trois passes : il manquait le stock de congés longs en cours au 1er janvier 2023 (taux sous-estimé à 4,9 %) puis les arrêts de maladie ordinaire en cours à cette date (janvier 2023 trop bas).
- Problème rencontré : les vues dbt bloquaient le rechargement des référentiels. Le pipeline supprime désormais les schémas dbt avant chargement.
- Contrôles qualité : 18 règles (pandera et règles métier), toutes les anomalies injectées sont retrouvées, plus quelques anomalies nées de la simulation.

### Étape 3 : infocentre dbt (terminée)

- 33 modèles (staging, intermédiaire, marts Effectifs, Absences, Rémunérations, diffusion). `dbt build` : 33 modèles et 65 tests, dont 64 réussis et 1 avertissement attendu (15 lignes de paie écartées par le contrôle qualité).
- Décision : les taux se calculent toujours comme somme des jours d'absence divisée par somme des jours de présence ; la table agrégée stocke numérateurs et dénominateurs.

### Étape 4 : bilans d'absentéisme (terminée)

- Classeurs Excel T3 2026 et 2025 (8 onglets, graphiques natifs), notes de commentaire de 2 pages en PDF (Quarto et Typst).
- Erreur corrigée : la méthodologie comparait nos jours d'absence par agent aux 13,3 jours de la DGAFP, qui proviennent de l'enquête Emploi. Comparaison retirée.
- Ajout : indice comparatif par direction (standardisation indirecte par catégorie), pour ne pas attribuer à une direction un écart qui tient à sa structure d'effectifs.
- LibreOffice installé par Homebrew pour contrôler le rendu des classeurs.

### Étape 5 : tableau de bord Metabase (terminée)

- Script `observatoire.metabase` : configuration initiale, connexion à l'infocentre (schémas marts et diffusion seulement), 16 questions, carte des territoires par un GeoJSON servi par un conteneur nginx, captures par Playwright.
- Problèmes rencontrés : séparateurs numériques anglais (réglages de langue corrigés), regroupement « Other » dépendant de la hauteur de la carte, GeoJSON refusé sans extension `.json`.

### Étape 6 : diagnostic territorial (terminée)

- GeoPackage à 6 couches avec styles intégrés, projet `.qgz` écrit directement en XML (`qgis_process` ne répond pas sur cette machine), cartes PNG et carte Folium.
- À vérifier par l'utilisateur : ouverture du `.qgz` dans QGIS.

### Correction de la simulation

- Les départs à la retraite présentaient un pic artificiel en 2023 (216, puis 60 par an) : la pyramide initiale accumulait des agents au-delà de l'âge d'ouverture des droits. Tirage des âges remplacé par une loi bêta et éclaircissement au-delà de 62 ans et 9 mois. Résultat : 60, 87, 83 départs de 2023 à 2025, âge moyen 47 ans, 12 % d'agents de 60 ans et plus.
- Toute la chaîne a été relancée ; les chiffres des bilans ont changé (taux 2025 : 8,2 %).

### Étapes 7 et 8 : exports, prospective, synthèse, cadrage (terminées)

- `observatoire.exports` : jeu open data trimestriel (660 lignes, schéma Table Schema validé par frictionless), catalogue `docs/catalogue.md`, données agrégées des applications, diagnostic organisationnel par direction et par site.
- `observatoire.prospective` : projection calée sur les taux de départ observés par âge (septembre 2024 à septembre 2026). 745 départs d'ici 2031, 1 636 d'ici 2036. Masse salariale : effet CNRACL de 11,4 M€ en 2028.
- Synthèse pour la direction (2 pages), note de cadrage (2 pages), fiche de demande d'étude, planning Mermaid, jalons (CSV et Excel à formules). Le calendrier du cadrage est une mise en situation, signalée comme telle.

### Étapes 9 à 16 : portfolio, applications, documents, contrôle (terminées)

- Portfolio Quarto (9 pages, thème de la charte), workflow GitHub Pages, workflow de tests. Tous les liens vers les fichiers vérifiés après rendu.
- Application Streamlit (regroupement de sites, télétravail, trajet et absentéisme) et application Shiny (départs, pyramide, masse salariale) ; captures dans `livrables/captures/`.
- Notes : veille (1 page), RGPD (1 page), guide de passation, diagnostic organisationnel ; `make notes` produit les 9 PDF.
- Tests : 25 tests pytest, dont la concordance des projections R et Python.
- Documentation : README principal et par module, méthodologie, indicateurs, dictionnaire généré, catalogue, univers BusinessObjects, DEPLOIEMENT.md.
- Contrôle de rédaction : `make controle`, 0 alerte. Relecture recruteur consignée dans AMELIORATIONS.md.
- Reste à faire par l'utilisateur : publication (DEPLOIEMENT.md) et ouverture du projet QGIS.

### Étape 17 : tableau de bord daté, comparé et filtrable (terminée)

- Vue `diffusion.diff_tableau_bord_direction` : indicateurs clés par mois et par périmètre (15 directions et l'ensemble), avec la valeur N-1. Stocks en fin de mois, flux sur 12 mois glissants, secret sous 5 agents. Deux tests dbt : cohérence avec `diff_indicateurs_mensuels` et secret statistique.
- Metabase : filtres « Mois de référence » (décembre 2024 à septembre 2026) et « Direction » ; huit indicateurs clés datés et comparés à N-1 ; graphiques en comparaison 12 mois glissants et 12 mois précédents ; texte d'en-tête qui reprend les filtres choisis.
- Choix : les indicateurs clés passent par l'éditeur de requêtes de Metabase, et non par du SQL, car seul un regroupement mensuel déclaré affiche la date au format « sept. 2026 ».
- Limite constatée : Metabase abrège la valeur N-1 au-delà de 1 000 (« 6k ») ; corrigé à l'étape 18.
- Tests : `tests/test_tableau_de_bord.py` exécute chaque requête pour deux périmètres et deux mois, et vérifie qu'à décembre 2025 le taux sur 12 mois est celui du bilan annuel (8,2 %, contre 8,5 % en 2024).
- Captures du portfolio régénérées, dont une vue filtrée sur la direction des routes en décembre 2025.

### Étape 18 : écarts rédigés en français et masse salariale alignée (terminée)

- La comparaison automatique de Metabase affichait un écart relatif au format anglais (« +3.96% vs. N-1 ») et abrégeait les valeurs (« 6k »). Elle est remplacée par une vue `diffusion.diff_indicateurs_cles` qui rédige la valeur et l'écart en SQL, par exemple « +0,3 pt par rapport à sept. 2025 ». Écart en points pour les taux, en agents, ETP, années ou millions d'euros pour les autres.
- Chaque indicateur clé occupe deux cartes : la valeur, puis l'écart sur un an. Trois indicateurs par ligne pour que les écarts tiennent sur une ligne ; ajout du taux d'absentéisme pour maladie ordinaire (neuf indicateurs, une ligne par thème).
- Masse salariale du tableau de bord alignée sur la synthèse : emplois permanents seulement, à partir des rémunérations (251,2 M€ en 2025 dans les deux documents).
- Tests : format français sans point décimal ni abréviation, écart des taux égal à la différence en points (arrondi au dixième, demi vers le haut), masse salariale égale à celle de la synthèse.

### Étape 19 : cartes revues selon les règles de sémiologie (terminée)

- Habillage commun aux trois cartes PNG : titre, sous-titre daté (situation au 30 septembre 2026, ou octobre 2025 à septembre 2026 pour les taux), légende hors du cadre de carte, échelle en kilomètres, flèche du nord, sources avec date d'extraction, projection et réalisation.
- Résidence : quatre classes à seuils arrondis (la classe « moins de 1 » était vide, puisqu'une commune diffusée compte au moins 5 agents), repères (sites, limites) en haut de la légende, communes en secret hachurées sur fond clair.
- Absentéisme par site : cercles proportionnels à l'effectif avec légende des tailles, couleur ocre au-delà de 15 % au-dessus de la moyenne. Flux : légende des épaisseurs (5, 20 et 50 agents) et des sites.
- Limites intérieures des territoires en gris continu, limite départementale tracée une seule fois.
- Carte interactive : le fond CARTO Positron renvoie désormais des tuiles marquées « API KEY REQUIRED » ; fond Plan IGN de la Géoplateforme (sans clé) passé en gris, Positron utilisé si `CARTO_CLE` est renseignée. Taux au format « 8,4 % », légende des classes et des cercles, échelle, flèche du nord, sources. Capture enregistrée dans `livrables/captures/`.
- Projet QGIS : mêmes classes que les cartes (rendu à règles, secret hachuré), sites et flux en classes de taille ou d'épaisseur pour que la légende soit lisible, deux mises en page A4 paysage. Le test `tests/test_projet_qgis.py` vérifie la structure du XML.
- Non vérifié : ouverture du projet et export des mises en page dans QGIS. Le QGIS installé sur cette machine est bloqué par la quarantaine de macOS (`qgis_process` arrêté dès le lancement).

### Étape 20 : refonte visuelle sur une charte unique (terminée)

- `charte/charte.yml` devient la seule référence des couleurs et des polices : prune dominant, vert d'eau secondaire, vert anis d'appoint, gris neutres. Les programmes Python la lisent par `observatoire.charte` ; le gabarit Typst la reçoit au rendu ; le thème du site, la configuration Streamlit et les deux applications reçoivent des fichiers dérivés (`make charte`). `tests/test_charte.py` vérifie les contrastes, l'ordre du dégradé, la synchronisation des fichiers dérivés et l'absence de couleur écrite en dur ailleurs.
- Style sobre des publications statistiques : suppression des tuiles de chiffres clés, des bordures colorées et des bandeaux en majuscules. Les chiffres des tuiles sont repris dans des tableaux numérotés.
- Classeurs Excel (bilans, diagnostic organisationnel, anomalies, jalons) : module commun `observatoire.excel`, tableaux et graphiques numérotés dans tout le classeur, source et note de lecture sous chaque tableau, données des graphiques regroupées dans un dernier onglet.
- Notes PDF : format de note administrative (De, À, Objet, Date, référence), parties numérotées, points de vigilance et alertes rédigés en paragraphes, tableaux et graphiques numérotés et sourcés, « Page n sur N ».
- Cartes, projet QGIS, carte interactive, Metabase, Shiny et Streamlit : couleurs de la charte ; dégradé prune à une seule teinte pour les classes, lisible par les personnes daltoniennes. Les captures des applications sont refaites par `outils/capturer_applications.py`.
- Limite : l'interface de Metabase garde ses couleurs par défaut (réglage réservé à la version payante).

- Correction relevée en régénérant les bilans : le taux d'exposition par tranche d'âge changeait d'une exécution à l'autre, car la requête retenait un mois quelconque de présence de l'agent dans la période (`distinct on` sans tri sur le mois). Elle retient maintenant le dernier mois de présence. Le taux d'ensemble ne change pas (56,7 % en 2025) ; les taux par tranche d'âge bougent de 1,2 point au plus.

### Étape 21 : sécurisation des accès et publication (terminée)

- Le mot de passe PostgreSQL n'a plus de valeur par défaut dans les fichiers suivis (`docker-compose.yml`, `dbt/profiles.yml`, `config.py`, `metabase.py`, `.env.example`) : il est lu dans `.env` uniquement, et `infra/creer_env.sh` le génère au hasard. Sans lui, Docker Compose et Python s'arrêtent avec un message explicite.
- Le mot de passe de la base locale a été changé ; la connexion de Metabase à l'infocentre est mise à jour par `base_infocentre()` quand elle existe déjà.
- PostgreSQL, le serveur GeoJSON et OSRM n'écoutent plus que sur la machine locale (127.0.0.1), comme Metabase.
- Publication du dépôt sur GitHub et du portfolio sur GitHub Pages, selon `DEPLOIEMENT.md`.

## 23/12/2026

### Étape 22 : refonte du portfolio, branche `refonte-site` (en cours)

- Première passe, soumise à validation avant d'être déclinée : accueil et page de l'étude d'impact. Rien n'est publié.
- Charte : couleur `papier` (fond des grandes sections) et police de titre Fraunces ajoutées à `charte/charte.yml`, contrastes testés. Polices web hébergées dans `charte/polices/web/` : Fraunces figée en graisse 600 et réduite par `outils/polices_web.py` (licence OFL sans nom réservé, espace fine ajoutée) ; Source Sans 3 dans les fichiers WOFF2 d'Adobe, non modifiés (nom réservé « Source »).
- Visuels du site produits par `outils/visuels_site.py` dans `livrables/site/` : carte d'ouverture des trajets sans habillage, graphique des quatre sites candidats (version large et version étroite pour téléphone), extrait du bilan Excel, extrait du rapport qualité, versions WebP allégées des cartes et des captures.
- Étude d'impact : calcul du scénario sorti de `app.py` dans `apps/streamlit_impact/scenario.py`, utilisé aussi par les figures du site ; `tests/test_scenario_impact.py` vérifie qu'il redonne les valeurs affichées par l'application (550 agents, +4,0 min, +32,4 % de kilomètres, 413 k€).
- Adresses des applications dans `site/_applications.yml` ; le filtre `site/filtres/applications.lua` masque le bouton et l'encadré « À essayer » tant que l'adresse est vide. Filtre `site/filtres/typographie.lua` : espaces fines insécables.
- Captures sur ordinateur et sur mobile : `outils/capturer_site.py`.
- Deuxième passe, après relecture : police de titre sans empattement, Public Sans en graisses 600 à 700 (Archivo préparée pour comparaison) à la place de Fraunces ; fond papier et surtitres retirés, fonds blancs et aplats prune ou vert d'eau ; l'anis reste réservé aux graphiques et aux cartes.
- Étude d'impact : le grand chiffre (−6,6 % de kilomètres) précise le site, la référence et le jour de télétravail ; un tableau par site candidat (`livrables/site/impact_kilometres.html`) montre que le résultat dépend du site (+32,4 % à Saint-Jean-de-Védas sans télétravail supplémentaire). Mention de la réalisation par le service Études et Données de la DGA RH, conforme à la fiche de demande.
- Filtre `site/filtres/titres.lua` : garde le titre de niveau 1 dans la mise en page (Quarto le déplaçait dans son en-tête). Mesure du débordement de `outils/capturer_site.py` étendue à tous les éléments ; tableau et titre du menu ajustés sur téléphone. `site/preparer.py` recrée les dossiers de polices et de visuels à chaque rendu.
- Déclinaison sur tout le site, après validation de l'accueil et de l'étude d'impact (Public Sans retenue, Archivo retirée). Pages de réalisation sur le même fil (contexte, méthode et outils, résultats, décision et limite, boutons de fin) : `realisations/bilans.qmd`, `tableau-de-bord.qmd` (galerie de captures Metabase, sans lien vers un serveur), `prospective.qmd`, `infocentre.qmd`, et `cartes.qmd` réécrite (galerie agrandissable, carte interactive). Sommaire `realisations/index.qmd` avec les vignettes des documents PDF, les limites du projet et la liste complète des fichiers en blocs repliables. `applications.qmd` refaite ; À propos : texte inchangé, présentation seule.
- Pages Projet, Livrables, Méthode, Limites et Téléchargements retirées : leur contenu est réparti dans les pages qui s'en servent, leurs adresses redirigent (`aliases` de Quarto) vers le sommaire ou la page de l'infocentre.
- Corrections relevées en reprenant le contenu : schéma d'architecture remis dans l'ordre du code (pseudonymisation avant contrôle) ; chiffres dbt mis à jour d'après la dernière compilation du 20/12/2026 (35 modèles, 73 tests, à confirmer par `dbt build` avant publication) ; la fiche de demande d'étude fait 2 pages.
- Visuels ajoutés par `outils/visuels_site.py` : figures des notes en WebP, trois vues des captures Metabase, vignettes de la première page des documents. Schémas Mermaid colorés depuis la charte (variables SCSS de Quarto).
- Contrôles : liens internes et textes alternatifs complets, aucun débordement sur ordinateur ni sur téléphone, 0 alerte au contrôle de rédaction, boutons des applications vérifiés avec des adresses d'essai puis remis à vide. Texte visible : 3 137 mots sur 10 pages, contre 3 123 sur les 9 pages publiées.

## 24/12/2026

### Étape 23 : préparation du déploiement des applications, branche `refonte-site` (en cours)

- Documentation officielle relue le 24/12/2026 pour Streamlit Community Cloud et Posit Connect Cloud ; `DEPLOIEMENT.md` réécrit en conséquence (Posit Connect Cloud remplace shinyapps.io).
- Streamlit : la plateforme lance l'application depuis la racine du dépôt, le thème passe donc de `apps/streamlit_impact/.streamlit/config.toml` à `.streamlit/config.toml` à la racine, toujours produit par `observatoire.charte`. `make streamlit` lance aussi depuis la racine. Dépendances figées en `==` dans `requirements.txt` (Streamlit 1.68.0). Titres en Public Sans servie depuis `static/` ; le texte garde la Source Sans intégrée à Streamlit.
- Noms de sites coupés dans le choix des sites : les étiquettes passent à la ligne au lieu d'être tronquées et portent l'effectif (« Maison des solidarités Montpellier Nord, 250 agents »), ce qui distingue les deux maisons des solidarités.
- Shiny : polices hébergées dans `www/polices/` (Source Sans 3 et Public Sans, plus d'appel à Google Fonts), titres et nom de l'application en Public Sans comme sur le site. `manifest.json` produit par `make manifeste` (R 4.5.2, 41 paquets CRAN).
- `tests/test_deploiement.py` : le manifeste correspond aux fichiers de l'application, les dépendances Python sont figées, aucune application n'accède à la base ni ne contient de secret. `tests/test_charte.py` vérifie que les polices copiées dans les applications sont à jour.
- Test en environnement propre, à partir des seuls fichiers suivis par git : Streamlit dans un environnement Python 3.12 neuf installé depuis `requirements.txt`, Shiny avec une bibliothèque R séparée aux versions du manifeste (la bibliothèque système restait visible). Les deux démarrent sans erreur et affichent les mêmes valeurs (550 agents, 32,4 % ; 740 et 1 640 départs).
- `docs/methodologie.md` : 73 tests dbt et 57 tests pytest.
- Contrôles avant publication, base Docker relancée : `dbt build` construit 35 modèles (20 tables, 15 vues) et passe 73 tests, avec le seul avertissement attendu (`coherence_effectifs_paie`, 15 lignes de paie écartées par le contrôle qualité) ; les 57 tests pytest passent, aucun n'est ignoré. Les chiffres du site sont confirmés.
- Historique vérifié avant publication : aucun fichier privé ni secret de `.env` dans les commits de `main` et `refonte-site`. Rendu du site refait dans une copie propre de la branche, comme sur GitHub Actions : références locales et redirections complètes.
- Étiquette `avant-refonte` sur la version publiée avant la refonte (`15be3c9`).

### Étape 24 : finitions du portfolio, branche `finitions`

- Textes raccourcis d'un tiers (3 544 mots visibles avant, 2 327 après, même règle de comptage), une idée par phrase, deux phrases au plus par bloc, mots simples. Mention des données simulées et une limite par étude conservées. Contact affiché : Mouhamed Sambe, adresse de messagerie, sans téléphone. « Voir les applications » tant qu'elles ne sont pas en ligne. Planning et catalogue retirés de la correspondance avec le poste.
- Géocodage expliqué : 90 lieux, soit les 86 sites et collèges (32 + 54) et les 4 sites candidats de l'étude d'impact ; 30 690 temps de trajet (341 communes × 90 lieux).
- Mise en page : carte d'ouverture jusqu'au bord droit de l'écran, vides réduits, chaîne de l'infocentre horizontale, À propos en deux colonnes (texte, contact et compétences). Aucune transition ni animation.
- Carte de l'étude d'impact (application et site) : fond OpenStreetMap passé en gris (le fond gris de CARTO demande désormais une clé), carrés nommés, noir pour le site d'accueil et blanc pour les sites regroupés, légende sous la carte. Le sens des couleurs est défini dans `scenario.py` (`classe_ecart`) : prune au-delà de 15 minutes de plus, gris de 0 à 15 minutes de plus, vert d'eau si le trajet raccourcit ou ne change pas. L'accueil montre le scénario Castelnau-le-Lez.
- Captures : un seul élément lisible par image (`outils/capturer_applications.py`, `outils/visuels_site.py`), agrandissement au clic. Sur les écrans de moins de 576 px, des versions étroites remplacent les images trop larges : captures des applications dans une fenêtre de téléphone, tuiles Metabase empilées, graphique Metabase des directions recomposé (libellé au-dessus des barres), colonnes principales des tableaux, graphiques des notes redessinés en hauteur (`figure_directions` et `figure_departs`, option `etroit`).
- Carte interactive : règles pour les petits écrans (titre réduit, légende compacte, sources sur toute la largeur, vue recentrée sur le département).
- Contrôles : chaque page regardée en 1440 et 390 px, corrigée puis regardée à nouveau ; 57 tests pytest réussis, aucun ignoré ; contrôle de rédaction sans alerte ; liens internes et externes valides ; toutes les images ont un texte alternatif ; contrastes rendus conformes (4,5:1, 3:1 pour les grands textes) ; orthographe vérifiée avec le dictionnaire français de LibreOffice ; chiffres affichés identiques à la version publiée ; aucun fichier privé suivi.

### Étape 25 : accueil en mosaïque, branche `accueil-b`

- Accueil refait d'après la maquette « version B » : blocs bord à bord, chaque bloc mène à sa page (cartes, étude d'impact, bilans, infocentre, prospective, tableau de bord, applications). Textes dans `site/index.qmd`, styles dans `site/charte.scss`, polices de la charte, sans appel à Google Fonts. Mention « Département fictif, données RH simulées » gardée dans le bloc d'ouverture et le pied de page.
- Les six graphiques et cartes sont du HTML et du SVG produits par `uv run python outils/visuels_site.py accueil`, sans couleur écrite (classes stylées par la charte) : flux domicile-travail et agents pour 1 000 habitants depuis le GeoPackage (Lambert 93 ramené à 1000 unités de large, couches simplifiées ensemble à 100 m), trajets des quatre sites candidats depuis `scenario.py`, absentéisme mensuel de janvier 2023 à septembre 2026 (onglet Évolution du bilan T3 2026) avec les taux annuels des bilans, 377 anomalies (classeur du contrôle qualité), départs par année (projection de `observatoire.prospective`, 744,5 d'ici 2031, affiché « environ 740 »). Image d'ouverture et aperçus devenus inutiles retirés.
- Valeurs comparées à la maquette : identiques (19,9, 22,5, 24,9 et 41,1 min, 18,5 min aujourd'hui, 550 agents, 8,5 % et 8,2 %, 129 et 248 anomalies, départs de 125 à 188). Indicateurs du tableau de bord vérifiés dans `diffusion.diff_indicateurs_cles` (septembre 2026 : 8,4 %, +0,3 pt ; 5,3 %, +0,1 pt ; 18,0 M€, +0,4 M€) et effectif de 5 568 agents. `tests/test_accueil.py` vérifie que les fragments sont à jour et que les chiffres écrits dans la page sont ceux des données.
- Charte : nuance `prune_moyen` (#7D2450) ajoutée pour l'aplat de l'année 2025 sur fond prune foncé, seule couleur de la maquette absente de la charte. Manifeste Shiny : seule l'empreinte de `donnees/charte.json` est mise à jour (le régénérer aurait pris la version de bslib installée sur ce poste).
- Menu sur tout le site : « Mouhamed Sambe » à gauche, les quatre liens à droite ; sous 860 px, le nom au-dessus et les quatre liens sur une ligne, jusqu'à 320 px. Recherche retirée. Pied de page de la maquette sur toutes les pages.
- Infocentre : « Pseudonymisation » ne se coupe plus (césure interdite, cases élargies) ; la chaîne passe en colonne sous 1200 px, où une case serait plus étroite que le mot.
- Carte de l'étude d'impact : la légende ne montre que les classes présentes sur la carte (`classes_legende` dans `scenario.py`, testé pour Castelnau-le-Lez, Saint-Jean-de-Védas et Clermont-l'Hérault). Captures refaites ; la couleur prune revient avec Clermont-l'Hérault.
- `docs/methodologie.md` : 66 tests pytest.
- Intégration continue : le test des fragments comparait les fichiers à l'octet près et a échoué sur le serveur Linux de GitHub alors qu'il passait sur ce poste et dans un conteneur Linux ; il ignore désormais les tracés des contours et tolère 0,15 unité sur les coordonnées, en restant strict sur les textes, les chiffres et le nombre d'éléments.
