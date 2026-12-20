# Dictionnaire des données

Généré par `python -m observatoire.documentation` à partir de la base et du manifeste dbt. Les tables du schéma `marts` sont réservées au service Études et Données ; les vues du schéma `diffusion` portent des données agrégées, secret statistique appliqué.


## diffusion.diff_absenteisme_annuel_direction

Absentéisme annuel par direction et catégorie. Les cellules de moins de 5 agents sont masquées.

| Colonne | Type | Description |
|---|---|---|
| `annee` | integer | année civile |
| `dga` | text | direction générale adjointe |
| `code_direction` | text | code de la direction |
| `nom_direction` | text | nom de la direction |
| `categorie` | text | catégorie hiérarchique (A, B, C) |
| `effectif_moyen` | numeric | jours de présence divisés par le nombre de jours de la période |
| `taux_absenteisme_sante` | numeric | jours d'absence pour raison de santé divisés par les jours de présence |
| `arrets_pour_100_agents` | numeric | arrêts pour raison de santé débutés pour 100 agents en effectif moyen |
| `secret_applique` | boolean | vrai si la cellule est masquée par le secret statistique |

## diffusion.diff_indicateurs_cles

Les neuf indicateurs clés du tableau de bord, une ligne par mois, périmètre et indicateur, avec la valeur et l'écart sur un an rédigés en français (écart en points pour les taux, en valeur pour les autres indicateurs).

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `libelle_mois` | text | libellé court du mois |
| `perimetre` | text | nom de la direction, ou « Ensemble de la collectivité » |
| `ordre` | integer | ordre d'affichage dans le tableau de bord |
| `code_indicateur` | text | code de l'indicateur clé |
| `indicateur` | text | libellé de l'indicateur clé |
| `periode` | text | fin de mois (situation) ou 12 mois glissants (flux) |
| `nature` | text | taux, agents, etp, millions ou ans : fixe le format et l'unité de l'écart |
| `valeur` | numeric | valeur de l'indicateur le mois de référence |
| `valeur_n1` | numeric | valeur de l'indicateur douze mois plus tôt |
| `libelle_mois_n1` | text | libellé du mois situé douze mois plus tôt |
| `ecart` | numeric | valeur moins valeur N-1, en points de pourcentage pour les taux |
| `unite_ecart` | text | unité de l'écart (pt, agents, ETP, M€, ans) |
| `valeur_texte` | text | valeur rédigée au format français, affichée dans le tableau de bord |
| `ecart_texte` | text | écart sur un an rédigé au format français, par exemple « -0,3 pt par rapport à sept. 2025 » |

## diffusion.diff_indicateurs_mensuels

Indicateurs clés mensuels de la collectivité, source du tableau de bord stratégique.

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `libelle_mois` | text | libellé court du mois |
| `code_trimestre` | text | trimestre au format AAAAT1 à AAAAT4 |
| `annee` | integer | année civile |
| `effectif_permanent` | numeric | agents sur emploi permanent en poste le dernier jour du mois |
| `etp_permanent` | numeric | ETP des agents sur emploi permanent |
| `age_moyen` | numeric | âge moyen des agents |
| `part_55_ans_plus` | numeric | part des agents de 55 ans et plus |
| `postes_ouverts` | bigint | postes budgétaires ouverts |
| `postes_vacants` | bigint | postes ouverts non pourvus |
| `taux_vacance` | numeric | postes vacants divisés par postes ouverts |
| `taux_absenteisme_sante` | numeric | jours d'absence pour raison de santé divisés par les jours de présence |
| `taux_absenteisme_mo` | numeric | taux d'absentéisme pour maladie ordinaire |
| `arrets_sante` | numeric | arrêts pour raison de santé débutés dans la période |
| `cout_estime_absences` | numeric | coût direct estimé des absences pour raison de santé |
| `masse_salariale` | numeric | coût employeur total du mois |

## diffusion.diff_residence_communes

Agents par commune de résidence. Les communes de moins de 5 agents sont masquées.

| Colonne | Type | Description |
|---|---|---|
| `code_commune` | text | code officiel géographique INSEE de la commune |
| `nom_commune` | text | nom de la commune |
| `code_territoire` | text | code du territoire d'action départemental (T1 à T6) |
| `nom_territoire` | text | nom du territoire d'action |
| `agents_residents` | bigint | agents sur emploi permanent résidant dans la commune |
| `duree_trajet_moyenne_min` | numeric | durée moyenne du trajet des résidents, en minutes |

## diffusion.diff_sites

Effectifs et absentéisme sur douze mois glissants par site, avec coordonnées, pour les cartes.

| Colonne | Type | Description |
|---|---|---|
| `code_site` | text | code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats) |
| `nom_site` | text | nom du site |
| `libelle_type_site` | text | libellé du type de site |
| `nom_commune` | text | nom de la commune |
| `nom_territoire` | text | nom du territoire d'action |
| `longitude` | double precision | longitude (WGS 84) |
| `latitude` | double precision | latitude (WGS 84) |
| `effectif` | bigint | nombre d'agents |
| `etp` | numeric | équivalent temps plein (quotité de travail) |
| `taux_absenteisme_12_mois` | numeric | taux d'absentéisme pour raison de santé sur les douze mois glissants qui se terminent le mois considéré |

## diffusion.diff_tableau_bord_direction

Indicateurs clés du tableau de bord par mois et par périmètre (chaque direction et l'ensemble de la collectivité), avec la valeur du même mois de l'année précédente (colonnes _n1). Effectifs, âge et vacance au dernier jour du mois ; absentéisme, masse salariale et coût des absences sur les 12 mois qui se terminent ce mois-là. La masse salariale couvre les seuls emplois permanents, comme la synthèse et la prospective. Valeurs masquées sous 5 agents.

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `libelle_mois` | text | libellé court du mois |
| `perimetre` | text | nom de la direction, ou « Ensemble de la collectivité » |
| `effectif_permanent` | numeric | agents sur emploi permanent en poste le dernier jour du mois |
| `effectif_permanent_n1` | numeric | agents sur emploi permanent en poste le dernier jour du mois ; valeur du même mois de l'année précédente |
| `etp_permanent` | numeric | ETP des agents sur emploi permanent |
| `etp_permanent_n1` | numeric | ETP des agents sur emploi permanent ; valeur du même mois de l'année précédente |
| `age_moyen` | numeric | âge moyen des agents |
| `age_moyen_n1` | numeric | âge moyen des agents ; valeur du même mois de l'année précédente |
| `part_55_ans_plus` | numeric | part des agents de 55 ans et plus |
| `part_55_ans_plus_n1` | numeric | part des agents de 55 ans et plus ; valeur du même mois de l'année précédente |
| `taux_vacance` | numeric | postes vacants divisés par postes ouverts |
| `taux_vacance_n1` | numeric | postes vacants divisés par postes ouverts ; valeur du même mois de l'année précédente |
| `taux_absenteisme_12_mois` | numeric | taux d'absentéisme pour raison de santé sur les douze mois glissants qui se terminent le mois considéré |
| `taux_absenteisme_12_mois_n1` | numeric | taux d'absentéisme pour raison de santé sur les douze mois glissants qui se terminent le mois considéré ; valeur du même mois de l'année précédente |
| `taux_absenteisme_mo_12_mois` | numeric | taux d'absentéisme pour maladie ordinaire sur les douze mois glissants qui se terminent le mois considéré |
| `taux_absenteisme_mo_12_mois_n1` | numeric | taux d'absentéisme pour maladie ordinaire sur les douze mois glissants qui se terminent le mois considéré ; valeur du même mois de l'année précédente |
| `masse_salariale_12_mois` | numeric | masse salariale chargée des emplois permanents sur douze mois glissants, en millions d'euros |
| `masse_salariale_12_mois_n1` | numeric | masse salariale chargée des emplois permanents sur douze mois glissants, en millions d'euros ; valeur du même mois de l'année précédente |
| `cout_absences_12_mois` | numeric | coût direct estimé des absences sur douze mois glissants, en millions d'euros |
| `cout_absences_12_mois_n1` | numeric | coût direct estimé des absences sur douze mois glissants, en millions d'euros ; valeur du même mois de l'année précédente |

## marts.agg_absenteisme_mensuel

Table agrégée de l'univers Absences pour les bilans et le tableau de bord. Numérateurs et dénominateurs sont stockés séparément : un taux se calcule toujours comme somme des jours d'absence divisée par somme des jours de présence, jamais comme moyenne de taux.

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `code_direction` | text | code de la direction |
| `dga` | text | direction générale adjointe |
| `code_site` | text | code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats) |
| `categorie` | text | catégorie hiérarchique (A, B, C) |
| `filiere` | text | filière statutaire |
| `statut` | text | titulaire, stagiaire, contractuel permanent ou contractuel non permanent |
| `sexe` | text | F ou M |
| `tranche_age` | text | tranche d'âge |
| `effectif_fin_mois` | bigint | agents en poste le dernier jour du mois |
| `jours_presence` | bigint | jours calendaires de présence sous contrat |
| `jours_presence_etp` | numeric | jours de présence pondérés par la quotité |
| `jours_absence_sante` | numeric | jours calendaires d'absence pour raison de santé (hors maternité et paternité) |
| `jours_maladie_ordinaire` | numeric | jours de congé de maladie ordinaire |
| `jours_longue_maladie` | numeric | jours de congé de longue maladie, longue durée ou grave maladie |
| `jours_accident_service` | numeric | jours d'absence pour accident de service ou du travail |
| `jours_accident_trajet` | numeric | jours d'absence pour accident de trajet |
| `jours_maladie_professionnelle` | numeric | jours d'absence pour maladie professionnelle |
| `jours_maternite` | numeric | jours de congé de maternité |
| `jours_paternite` | numeric | jours de congé de paternité et d'accueil de l'enfant |
| `jours_compressibles` | numeric | jours d'absence pour maladie ordinaire et accidents |
| `arrets_sante` | numeric | arrêts pour raison de santé débutés dans la période |
| `arrets_maladie_ordinaire` | numeric | arrêts de maladie ordinaire débutés dans le mois |
| `arrets_mo_courts` | numeric | arrêts de maladie ordinaire de 7 jours ou moins débutés dans le mois |
| `arrets_mo_1_3_jours` | numeric | arrêts de maladie ordinaire de 1 à 3 jours débutés dans le mois |
| `arrets_accident_service` | numeric | arrêts pour accident de service ou du travail débutés dans le mois |
| `duree_totale_arrets_sante` | numeric | somme des durées des arrêts pour raison de santé débutés dans le mois |
| `cout_estime_absences` | numeric | coût direct estimé des absences pour raison de santé |

## marts.agg_masse_salariale

Masse salariale mensuelle agrégée (rémunérations brutes et charges patronales, approche chapitre 012).

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `annee` | integer | année civile |
| `code_direction` | text | code de la direction |
| `dga` | text | direction générale adjointe |
| `categorie` | text | catégorie hiérarchique (A, B, C) |
| `filiere` | text | filière statutaire |
| `statut` | text | titulaire, stagiaire, contractuel permanent ou contractuel non permanent |
| `agents_payes` | bigint | nombre d'agents ayant une paie dans le mois |
| `traitement_indiciaire` | double precision | traitement indiciaire brut : indice majoré × valeur du point × quotité |
| `nbi` | double precision | nouvelle bonification indiciaire, en euros |
| `regime_indemnitaire` | double precision | IFSE et CIA, en euros |
| `sft` | double precision | supplément familial de traitement, en euros |
| `heures_supplementaires` | double precision | heures supplémentaires payées (IHTS), en euros |
| `retenues_absence` | double precision | retenues pour absence, en euros |
| `remuneration_brute` | double precision | rémunération brute totale, en euros |
| `charges_patronales` | double precision | cotisations employeur (CNRACL ou régime général et Ircantec, maladie, CNFPT, CDG, FNAL) |
| `cout_total` | double precision | coût employeur : brut et charges patronales |

## marts.dim_agent

Attributs stables de l'agent (pseudonymisé). La commune de résidence est une donnée sensible, jamais diffusée sous le seuil de 5 agents.

| Colonne | Type | Description |
|---|---|---|
| `agent_id` | text | pseudonyme de l'agent (HMAC-SHA256 du matricule) |
| `sexe` | text | F ou M |
| `libelle_sexe` | text | Femme ou Homme |
| `mois_naissance` | date | premier jour du mois de naissance (minimisation) |
| `annee_naissance` | integer | année de naissance |
| `date_entree_collectivite` | date | date d'entrée dans la collectivité |
| `code_commune_residence` | text | code INSEE de la commune de résidence de l'agent |
| `commune_residence` | text | nom de la commune de résidence |
| `code_territoire_residence` | text | territoire d'action de la commune de résidence |
| `territoire_residence` | text | territoire d'action de résidence |
| `densite_commune_residence` | text | niveau de densité de la commune de résidence |
| `teletravail_jours_semaine` | integer | jours de télétravail autorisés par semaine |
| `nb_enfants_a_charge` | integer | nombre d'enfants à charge (supplément familial de traitement) |
| `code_site_actuel` | text | site de la dernière affectation connue |
| `duree_trajet_min` | double precision | durée du trajet domicile-site en voiture, en minutes (OSRM, sans congestion) |
| `distance_trajet_km` | double precision | distance routière domicile-site, en kilomètres (OSRM) |

## marts.dim_commune

Communes de l'Hérault (contours IGN, population INSEE, grille de densité INSEE 2024).

| Colonne | Type | Description |
|---|---|---|
| `code_commune` | text | code officiel géographique INSEE de la commune |
| `nom_commune` | text | nom de la commune |
| `population` | integer | population municipale (INSEE) |
| `code_epci` | text | numéro SIREN de l'EPCI |
| `code_territoire` | text | code du territoire d'action départemental (T1 à T6) |
| `densite_code` | text | niveau de la grille communale de densité INSEE (1 à 7) |
| `densite_libelle` | text | libellé du niveau de densité INSEE |
| `lon_centre` | double precision | longitude du centre de la commune (WGS 84) |
| `lat_centre` | double precision | latitude du centre de la commune (WGS 84) |
| `geom` | USER-DEFINED | géométrie (Lambert 93, EPSG:2154) |
| `nom_territoire` | text | nom du territoire d'action |

## marts.dim_direction

Directions et direction générale adjointe de rattachement.

| Colonne | Type | Description |
|---|---|---|
| `code_direction` | text | code de la direction |
| `nom_direction` | text | nom de la direction |
| `dga` | text | direction générale adjointe |

## marts.dim_mois

Dimension temps au mois, avec trimestre au format 2026T3.

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `fin_mois` | date | dernier jour du mois |
| `annee` | integer | année civile |
| `trimestre` | integer | numéro du trimestre (1 à 4) |
| `code_trimestre` | text | trimestre au format AAAAT1 à AAAAT4 |
| `jours_mois` | integer | nombre de jours du mois |
| `code_mois` | text | mois au format AAAA-MM |
| `libelle_mois` | text | libellé court du mois |

## marts.dim_motif

Motifs d'absence. « Raison de santé » exclut maternité et paternité ; « compressible » regroupe maladie ordinaire et accidents.

| Colonne | Type | Description |
|---|---|---|
| `code_motif` | text | code du motif d'absence |
| `libelle_motif` | text | libellé du motif d'absence |
| `groupe_motif` | text | regroupement des motifs d'absence |
| `raison_sante` | boolean | motif relevant de la santé (hors maternité et paternité) |
| `compressible` | boolean | motif sur lequel la prévention a prise (maladie ordinaire, accidents) |

## marts.dim_poste

Postes budgétaires et leurs attributs (direction, site, métier, catégorie, filière, grade, encadrement).

| Colonne | Type | Description |
|---|---|---|
| `poste_id` | text | identifiant du poste budgétaire |
| `code_direction` | text | code de la direction |
| `nom_direction` | text | nom de la direction |
| `dga` | text | direction générale adjointe |
| `code_site` | text | code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats) |
| `nom_site` | text | nom du site |
| `libelle_type_site` | text | libellé du type de site |
| `code_territoire_site` | text | territoire d'action du site d'affectation |
| `territoire_site` | text | territoire d'action du site |
| `metier` | text | métier du poste |
| `categorie` | text | catégorie hiérarchique (A, B, C) |
| `filiere` | text | filière statutaire |
| `grade` | text | grade statutaire |
| `encadrant` | boolean | poste d'encadrement |
| `date_creation` | date | date de création du poste |
| `date_suppression` | date | date de suppression du poste |

## marts.dim_site

Sites géolocalisés (géocodage BAN), rattachés à un territoire d'action. Géométrie en Lambert-93.

| Colonne | Type | Description |
|---|---|---|
| `code_site` | text | code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats) |
| `nom_site` | text | nom du site |
| `type_site` | text | type de site (siège, solidarités, routes, collège, culture, environnement, candidat) |
| `libelle_type_site` | text | libellé du type de site |
| `code_commune` | text | code officiel géographique INSEE de la commune |
| `nom_commune` | text | nom de la commune |
| `code_territoire` | text | code du territoire d'action départemental (T1 à T6) |
| `nom_territoire` | text | nom du territoire d'action |
| `longitude` | double precision | longitude (WGS 84) |
| `latitude` | double precision | latitude (WGS 84) |
| `geom` | USER-DEFINED | géométrie (Lambert 93, EPSG:2154) |

## marts.fct_absences_mensuelles

Univers Absences, niveau jour. Jours calendaires d'absence par arrêt, affectation et mois, et coût direct estimé.

| Colonne | Type | Description |
|---|---|---|
| `arret_id` | text | identifiant de l'arrêt consolidé (arrêt initial et prolongations contiguës) |
| `agent_id` | text | pseudonyme de l'agent (HMAC-SHA256 du matricule) |
| `affectation_id` | text | identifiant de l'affectation (un agent sur un poste, entre deux dates) |
| `mois` | date | premier jour du mois |
| `code_motif` | text | code du motif d'absence |
| `groupe_motif` | text | regroupement des motifs d'absence |
| `raison_sante` | boolean | motif relevant de la santé (hors maternité et paternité) |
| `compressible` | boolean | motif sur lequel la prévention a prise (maladie ordinaire, accidents) |
| `jours_absence` | integer | jours calendaires d'absence |
| `cout_estime` | numeric | coût direct estimé : coût employeur journalier multiplié par les jours d'absence |

## marts.fct_arrets

Univers Absences, niveau arrêt. Un arrêt consolidé par ligne, avec classe de durée et rattachement au poste occupé au début de l'arrêt.

| Colonne | Type | Description |
|---|---|---|
| `arret_id` | text | identifiant de l'arrêt consolidé (arrêt initial et prolongations contiguës) |
| `agent_id` | text | pseudonyme de l'agent (HMAC-SHA256 du matricule) |
| `code_motif` | text | code du motif d'absence |
| `groupe_motif` | text | regroupement des motifs d'absence |
| `raison_sante` | boolean | motif relevant de la santé (hors maternité et paternité) |
| `compressible` | boolean | motif sur lequel la prévention a prise (maladie ordinaire, accidents) |
| `date_debut` | date | date de début |
| `date_fin` | date | date de fin (incluse) |
| `duree_jours` | integer | durée calendaire de l'arrêt consolidé |
| `nb_prolongations` | bigint | nombre de prolongations rattachées à l'arrêt |
| `delai_saisie_jours` | integer | jours entre le début de l'arrêt et sa saisie dans le SIRH |
| `classe_duree` | text | classe de durée de l'arrêt |
| `arret_court` | boolean | arrêt de maladie ordinaire de 7 jours ou moins |
| `mois_debut` | date | mois de début de l'arrêt |
| `debute_dans_periode` | boolean | arrêt débuté entre le début et la fin de la période observée |
| `statut` | text | titulaire, stagiaire, contractuel permanent ou contractuel non permanent |
| `emploi_permanent` | boolean | titulaire, stagiaire ou contractuel sur emploi permanent |
| `code_direction` | text | code de la direction |
| `dga` | text | direction générale adjointe |
| `code_site` | text | code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats) |
| `categorie` | text | catégorie hiérarchique (A, B, C) |
| `filiere` | text | filière statutaire |
| `metier` | text | métier du poste |
| `sexe` | text | F ou M |
| `age_debut_arret` | integer | âge révolu au premier jour de l'arrêt |
| `duree_trajet_min` | double precision | durée du trajet domicile-site en voiture, en minutes (OSRM, sans congestion) |

## marts.fct_effectifs_mensuels

Univers Effectifs. Photographie au dernier jour du mois, une ligne par agent présent. L'effectif physique compte les agents, l'ETP somme les quotités de temps de travail.

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `agent_id` | text | pseudonyme de l'agent (HMAC-SHA256 du matricule) |
| `affectation_id` | text | identifiant de l'affectation (un agent sur un poste, entre deux dates) |
| `poste_id` | text | identifiant du poste budgétaire |
| `statut` | text | titulaire, stagiaire, contractuel permanent ou contractuel non permanent |
| `emploi_permanent` | boolean | titulaire, stagiaire ou contractuel sur emploi permanent |
| `etp` | numeric | équivalent temps plein (quotité de travail) |
| `code_direction` | text | code de la direction |
| `dga` | text | direction générale adjointe |
| `code_site` | text | code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats) |
| `code_territoire_site` | text | territoire d'action du site d'affectation |
| `metier` | text | métier du poste |
| `categorie` | text | catégorie hiérarchique (A, B, C) |
| `filiere` | text | filière statutaire |
| `grade` | text | grade statutaire |
| `encadrant` | boolean | poste d'encadrement |
| `sexe` | text | F ou M |
| `age` | integer | âge révolu au dernier jour du mois |
| `tranche_age` | text | tranche d'âge |
| `anciennete_annees` | numeric | ancienneté dans la collectivité, en années |
| `code_commune_residence` | text | code INSEE de la commune de résidence de l'agent |
| `code_territoire_residence` | text | territoire d'action de la commune de résidence |
| `teletravail_jours_semaine` | integer | jours de télétravail autorisés par semaine |
| `duree_trajet_min` | double precision | durée du trajet domicile-site en voiture, en minutes (OSRM, sans congestion) |
| `distance_trajet_km` | double precision | distance routière domicile-site, en kilomètres (OSRM) |

## marts.fct_mouvements

Entrées (recrutements, remplacements) et sorties (retraite, mutation, démission, fin de contrat...) sur la période.

| Colonne | Type | Description |
|---|---|---|
| `sens` | text | Entrée ou Sortie |
| `agent_id` | text | pseudonyme de l'agent (HMAC-SHA256 du matricule) |
| `poste_id` | text | identifiant du poste budgétaire |
| `statut` | text | titulaire, stagiaire, contractuel permanent ou contractuel non permanent |
| `date_mouvement` | date | date de l'entrée ou de la sortie |
| `motif` | text | motif du mouvement (recrutement, retraite, mutation, démission, fin de contrat) |

## marts.fct_postes_mensuels

Postes budgétaires ouverts au dernier jour du mois et indicateur de poste pourvu par un agent sur emploi permanent.

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `poste_id` | text | identifiant du poste budgétaire |
| `code_direction` | text | code de la direction |
| `dga` | text | direction générale adjointe |
| `code_site` | text | code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats) |
| `categorie` | text | catégorie hiérarchique (A, B, C) |
| `filiere` | text | filière statutaire |
| `encadrant` | boolean | poste d'encadrement |
| `pourvu` | boolean | poste occupé le dernier jour du mois |

## marts.fct_remunerations_mensuelles

Univers Rémunérations. Éléments de paie mensuels par agent, rattachés au poste.

| Colonne | Type | Description |
|---|---|---|
| `mois` | date | premier jour du mois |
| `annee` | integer | année civile |
| `agent_id` | text | pseudonyme de l'agent (HMAC-SHA256 du matricule) |
| `poste_id` | text | identifiant du poste budgétaire |
| `statut` | text | titulaire, stagiaire, contractuel permanent ou contractuel non permanent |
| `emploi_permanent` | boolean | titulaire, stagiaire ou contractuel sur emploi permanent |
| `quotite` | numeric | quotité de travail (1 = temps plein) |
| `indice_majore` | integer | indice majoré de l'agent |
| `code_direction` | text | code de la direction |
| `dga` | text | direction générale adjointe |
| `code_site` | text | code du site d'affectation (S pour les sites, C pour les collèges, K pour les sites candidats) |
| `categorie` | text | catégorie hiérarchique (A, B, C) |
| `filiere` | text | filière statutaire |
| `traitement_indiciaire` | double precision | traitement indiciaire brut : indice majoré × valeur du point × quotité |
| `nbi` | double precision | nouvelle bonification indiciaire, en euros |
| `ifse` | double precision | indemnité de fonctions, de sujétions et d'expertise (RIFSEEP) |
| `cia` | double precision | complément indemnitaire annuel, versé en novembre |
| `sft` | double precision | supplément familial de traitement, en euros |
| `heures_supplementaires` | double precision | heures supplémentaires payées (IHTS), en euros |
| `retenue_absence` | double precision | retenue pour absence (jour de carence, demi-traitement), en euros |
| `brut_total` | double precision | rémunération brute du mois, après retenues |
| `charges_patronales` | double precision | cotisations employeur (CNRACL ou régime général et Ircantec, maladie, CNFPT, CDG, FNAL) |
| `cout_total` | double precision | coût employeur : brut et charges patronales |
