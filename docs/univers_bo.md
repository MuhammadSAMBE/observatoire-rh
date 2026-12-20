# Correspondance entre l'infocentre et un univers SAP BusinessObjects

L'infocentre dbt peut alimenter un univers BusinessObjects (couche sémantique `.unx` conçue dans l'Information Design Tool) sans changer les tables. Ce document décrit l'univers « RH Observatoire » tel qu'il serait construit sur le schéma `marts` : la fondation de données (tables et jointures), la couche de gestion (dimensions, indicateurs, filtres) et les contextes qui évitent les pièges de jointure.

Le parallèle est direct : une table de faits dbt correspond à une table de faits de la fondation, un modèle `dim_` à une classe de dimensions, un test dbt à une règle que l'univers suppose vérifiée sans la contrôler.

## Fondation de données

### Tables

| Table de la fondation | Modèle dbt | Grain |
|---|---|---|
| DIM_MOIS | `marts.dim_mois` | un mois |
| DIM_DIRECTION | `marts.dim_direction` | une direction |
| DIM_SITE | `marts.dim_site` | un site |
| DIM_POSTE | `marts.dim_poste` | un poste budgétaire |
| DIM_MOTIF | `marts.dim_motif` | un motif d'absence |
| DIM_AGENT | `marts.dim_agent` | un agent (pseudonyme) |
| DIM_COMMUNE | `marts.dim_commune` | une commune |
| FCT_EFFECTIFS | `marts.fct_effectifs_mensuels` | un agent en poste un mois donné (photo au dernier jour) |
| FCT_ABSENCES | `marts.fct_absences_mensuelles` | un arrêt découpé par mois |
| FCT_ARRETS | `marts.fct_arrets` | un arrêt consolidé (prolongations incluses) |
| FCT_REMUNERATIONS | `marts.fct_remunerations_mensuelles` | une paie mensuelle d'un agent |
| FCT_POSTES | `marts.fct_postes_mensuels` | un poste ouvert un mois donné |
| AGG_ABSENTEISME | `marts.agg_absenteisme_mensuel` | table agrégée (navigation agrégée) |

### Jointures

| Jointure | Cardinalité |
|---|---|
| FCT_EFFECTIFS.mois = DIM_MOIS.mois | n-1 |
| FCT_EFFECTIFS.code_direction = DIM_DIRECTION.code_direction | n-1 |
| FCT_EFFECTIFS.code_site = DIM_SITE.code_site | n-1 |
| FCT_EFFECTIFS.agent_id = DIM_AGENT.agent_id | n-1 |
| FCT_ABSENCES.mois = DIM_MOIS.mois | n-1 |
| FCT_ABSENCES.code_motif = DIM_MOTIF.code_motif | n-1 |
| FCT_ABSENCES.agent_id = DIM_AGENT.agent_id | n-1 |
| FCT_REMUNERATIONS.mois = DIM_MOIS.mois | n-1 |
| FCT_REMUNERATIONS.code_direction = DIM_DIRECTION.code_direction | n-1 |
| FCT_POSTES.mois = DIM_MOIS.mois | n-1 |
| FCT_POSTES.code_direction = DIM_DIRECTION.code_direction | n-1 |
| DIM_AGENT.code_commune_residence = DIM_COMMUNE.code_commune | n-1 |

La direction d'un arrêt n'est pas portée par FCT_ABSENCES : elle s'obtient par l'affectation du mois. Pour éviter une jointure ambiguë, l'univers passe par la table dérivée `ABS_DIRECTION` (vue SQL de la fondation) qui ajoute `code_direction` et `categorie` à chaque ligne d'absence à partir de `intermediaire.int_affectations_mois`.

### Contextes

Les tables de faits partagent les dimensions mois, direction et agent : sans contexte, une requête qui mélange effectifs et jours d'absence multiplie les lignes (piège en éventail et piège en abîme). Quatre contextes sont définis.

| Contexte | Tables de faits | Usage |
|---|---|---|
| C_EFFECTIFS | FCT_EFFECTIFS | effectifs, ETP, pyramide des âges, encadrement |
| C_ABSENCES | FCT_ABSENCES, ABS_DIRECTION | jours d'absence par motif, coût estimé |
| C_REMUNERATIONS | FCT_REMUNERATIONS | masse salariale, chapitre 012 |
| C_POSTES | FCT_POSTES | postes ouverts, vacance |

Une requête qui combine un indicateur de deux contextes produit deux requêtes SQL synchronisées par Web Intelligence sur les dimensions communes (mois, direction). C'est le comportement attendu pour le taux d'absentéisme, dont le numérateur (jours d'absence) et le dénominateur (jours de présence) viennent de deux faits. Pour les utilisateurs, l'indicateur « Taux d'absentéisme » est calculé sur la table agrégée AGG_ABSENTEISME, qui porte les deux termes et évite cette synchronisation.

## Couche de gestion

### Classes et dimensions

| Classe | Dimension | Colonne source | Remarque |
|---|---|---|---|
| Temps | Année | DIM_MOIS.annee | |
| Temps | Trimestre | DIM_MOIS.code_trimestre | format 2026T3 |
| Temps | Mois | DIM_MOIS.libelle_mois | tri sur DIM_MOIS.mois |
| Organisation | DGA | DIM_DIRECTION.dga | hiérarchie DGA, direction, site |
| Organisation | Direction | DIM_DIRECTION.nom_direction | |
| Organisation | Site | DIM_SITE.nom_site | |
| Organisation | Territoire du site | DIM_SITE.nom_territoire | |
| Poste | Catégorie | FCT_EFFECTIFS.categorie | A, B, C |
| Poste | Filière | FCT_EFFECTIFS.filiere | |
| Poste | Métier | FCT_EFFECTIFS.metier | |
| Poste | Encadrant | FCT_EFFECTIFS.encadrant | |
| Agent | Statut | FCT_EFFECTIFS.statut | titulaire, stagiaire, contractuel |
| Agent | Sexe | DIM_AGENT.libelle_sexe | |
| Agent | Tranche d'âge | FCT_EFFECTIFS.tranche_age | âge au dernier jour du mois |
| Agent | Territoire de résidence | DIM_AGENT.territoire_residence | aucune dimension plus fine (commune) n'est exposée |
| Absence | Motif | DIM_MOTIF.libelle_motif | |
| Absence | Groupe de motifs | DIM_MOTIF.groupe_motif | |
| Absence | Classe de durée | FCT_ARRETS.classe_duree | |

L'identifiant pseudonymisé de l'agent n'est pas exposé dans la couche de gestion. Il reste dans la fondation pour les jointures.

### Indicateurs

| Indicateur | Définition SQL (projection) | Agrégation |
|---|---|---|
| Effectif | `count(FCT_EFFECTIFS.agent_id)` | somme |
| ETP | `sum(FCT_EFFECTIFS.etp)` | somme |
| Âge moyen | `avg(FCT_EFFECTIFS.age)` | base de données (non additif) |
| Jours d'absence santé | `sum(AGG_ABSENTEISME.jours_absence_sante)` | somme |
| Jours de présence | `sum(AGG_ABSENTEISME.jours_presence)` | somme |
| Taux d'absentéisme | `sum(jours_absence_sante) / sum(jours_presence)` | base de données (jamais une moyenne de taux) |
| Arrêts pour 100 agents | `100 * sum(arrets_sante) / (sum(jours_presence) / nombre de jours de la période)` | base de données |
| Coût estimé des absences | `sum(AGG_ABSENTEISME.cout_estime_absences)` | somme |
| Masse salariale chargée | `sum(FCT_REMUNERATIONS.cout_total)` | somme |
| Brut total | `sum(FCT_REMUNERATIONS.brut_total)` | somme |
| Postes vacants | `sum(case when not FCT_POSTES.pourvu then 1 else 0 end)` | somme |
| Taux de vacance | `postes vacants / postes ouverts` | base de données |

Les indicateurs de taux sont déclarés avec une projection « base de données » pour que Web Intelligence recalcule le rapport à chaque niveau d'agrégation au lieu d'additionner ou de moyenner des taux. C'est la même règle que dans les modèles dbt et les bilans Excel.

Les effectifs sont des photos mensuelles : sommer l'effectif sur plusieurs mois n'a pas de sens. L'indicateur « Effectif » porte donc un filtre obligatoire sur un mois unique ; l'indicateur « Effectif moyen » divise les jours de présence par le nombre de jours de la période.

### Filtres prédéfinis

| Filtre | Condition |
|---|---|
| Emploi permanent | `FCT_EFFECTIFS.emploi_permanent = true` (obligatoire dans C_EFFECTIFS) |
| Raison de santé | `DIM_MOTIF.raison_sante = true` |
| Absences compressibles | `DIM_MOTIF.compressible = true` |
| Dernier mois disponible | `DIM_MOIS.mois = (select max(mois) from marts.dim_mois)` |
| Année civile en cours | `DIM_MOIS.annee = extract(year from current_date)` |
| Douze derniers mois | `DIM_MOIS.mois > (select max(mois) from marts.dim_mois) - interval '12 months'` |

### Sécurité

Un profil de sécurité des données restreint chaque direction à ses lignes (`DIM_DIRECTION.code_direction` égal à l'attribut de l'utilisateur), sauf pour la DGA RH et la direction générale. Un profil de sécurité de la couche de gestion masque la classe Agent aux utilisateurs des directions. Le secret statistique n'est pas garanti par l'univers : les rapports destinés aux directions sont construits sur le schéma `diffusion`, où le seuil de 5 agents est déjà appliqué.

## Migration progressive

Les rapports Web Intelligence existants peuvent être repointés sur cet univers sans être réécrits si les noms des objets sont repris à l'identique. La recette consiste à comparer, pour les trois derniers bilans, les chiffres des anciens rapports avec ceux de l'infocentre. Une partie des écarts est attendue : elle tient aux lignes écartées par le contrôle qualité, listées dans `livrables/qualite/anomalies.xlsx`.
