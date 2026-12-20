---
title: "Note RGPD : traitement de l'observatoire RH"
destinataire: "Délégué à la protection des données"
objet: "Description du traitement pour le registre et l'avis du délégué à la protection des données"
reference: "SED-RGPD-2026-01"
confidentialite: "Mise en situation : collectivité fictive"
---

# Finalité

Le traitement produit des statistiques agrégées sur les effectifs, les absences et les rémunérations des agents, pour le pilotage des ressources humaines, la préparation budgétaire et le rapport social unique. Il ne sert à aucune décision individuelle : aucun agent n'est évalué, sélectionné ni contrôlé à partir de ses résultats.

*Base légale.* Mission d'intérêt public et obligation légale (article 6, paragraphe 1, points c et e du RGPD) : le rapport social unique est prévu par l'article L. 231-1 du code général de la fonction publique et le décret n° 2020-1493. Les motifs d'absence sont des données de santé (article 9) ; leur traitement relève de la gestion des ressources humaines et de la médecine préventive (article 9, paragraphe 2, point b) et se limite aux catégories de motifs, sans diagnostic.

# Données traitées

Tableau : Données traitées et mesures de minimisation

| Catégorie | Données | Mesure de minimisation |
|---|---|---|
| Identification | matricule | remplacé par un pseudonyme dès l'extraction |
| Identité | nom, prénom | supprimés avant chargement |
| État civil | date de naissance, sexe | date ramenée au mois de naissance |
| Résidence | commune | ni adresse ni coordonnées |
| Carrière | statut, grade, catégorie, poste, quotité | |
| Absences | motif (catégorie), dates | aucun diagnostic, aucun certificat |
| Rémunération | éléments de paie mensuels | |

Source : extraction SIRH de l'observatoire RH, schéma des tables chargées.

Lecture : le matricule est remplacé par un pseudonyme dès l'extraction ; le nom et le prénom ne sont jamais chargés.

# Mesures de protection

*Pseudonymisation.* Le matricule est remplacé par un code calculé par HMAC-SHA256 avec une clé secrète. Sans la clé, conservée par le seul service Études et Données hors du dépôt de code, le code ne permet pas de retrouver le matricule, même par essais successifs sur tous les matricules possibles. Les données restent personnelles au sens du RGPD : la pseudonymisation réduit le risque, elle ne rend pas les données anonymes.

*Secret statistique.* Aucun résultat diffusé ne porte sur moins de 5 agents. Un secret secondaire masque une seconde cellule lorsqu'une seule cellule d'un total est masquée. Les effectifs publiés dans les applications sont arrondis aléatoirement à un multiple de 5. Des tests automatiques vérifient ces règles à chaque production.

*Cloisonnement.* L'extraction nominative ne quitte pas le poste de traitement. La base est accessible au seul service ; les directions consultent un tableau de bord branché sur les vues agrégées du schéma de diffusion, jamais sur les tables détaillées.

# Durées de conservation

L'extraction nominative est supprimée après chargement et contrôle. Les tables pseudonymisées sont conservées sur une profondeur glissante de dix ans, nécessaire aux séries du rapport social unique et à la projection des départs. Les résultats agrégés sont conservés sans limite.

# Destinataires

Service Études et Données (données pseudonymisées), direction générale et directions (agrégats), représentants du personnel et public (rapport social unique, jeu open data).

# Droits des personnes

Les agents sont informés du traitement par l'intranet et la note annuelle sur les traitements de données RH. Les droits d'accès, de rectification et de limitation s'exercent auprès du délégué à la protection des données ; la rectification d'une donnée source se fait dans le SIRH et se répercute au chargement suivant. Le droit d'opposition est limité : il ne s'applique pas à la production du rapport social unique, qui répond à une obligation légale ; pour les études relevant de la mission d'intérêt public, une demande d'opposition est examinée par le délégué (article 21 du RGPD).

# Points soumis à l'avis du délégué

Le seuil de 5 agents, le choix de ne pas réaliser d'analyse d'impact (traitement statistique de données pseudonymisées, sans décision individuelle ni croisement avec d'autres fichiers), et la durée de conservation de dix ans.
