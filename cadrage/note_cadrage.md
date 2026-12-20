---
title: "Note de cadrage : observatoire RH"
destinataire: "Directrice générale adjointe ressources humaines, présidente du comité de pilotage"
objet: "Mise en place d'un observatoire des ressources humaines et de l'infocentre associé"
reference: "SED-CAD-2026-01"
date_note: "4 septembre 2026"
confidentialite: "Mise en situation : collectivité, calendrier et données fictifs"
---

# Contexte

La DGA Ressources humaines produit aujourd'hui ses bilans à partir d'extractions ponctuelles du SIRH retraitées dans des classeurs. Chaque bilan d'absentéisme demande environ huit jours de travail, les définitions varient d'une année à l'autre et les directions reçoivent des chiffres qu'elles ne peuvent pas rapprocher de leurs propres tableaux. Le rapport social unique (décret n° 2020-1493) et la préparation budgétaire du chapitre 012 imposent pourtant des chiffres stables et justifiables.

La hausse du taux employeur CNRACL (décret n° 2025-86), la montée des départs à la retraite et la durée croissante des arrêts de travail rendent ces besoins plus pressants.

# Objectifs

Le projet doit doter le service Études et Données d'une chaîne de production unique, depuis l'extraction du SIRH jusqu'aux restitutions. Les objectifs mesurables sont les suivants :

- produire le bilan trimestriel de l'absentéisme en moins de deux jours après la stabilisation des données ;
- partager une seule définition de chaque indicateur, documentée et testée ;
- ouvrir aux directions un tableau de bord agrégé, sans accès aux données individuelles ;
- disposer d'un outil de prospective des départs et de la masse salariale pour le dialogue budgétaire.

# Périmètre

Le périmètre couvre les agents sur emploi permanent (titulaires, stagiaires et contractuels permanents) et les contractuels de remplacement pour le suivi des coûts. Les assistants familiaux et les vacataires sont exclus de la première version. L'historique repris commence au 1er janvier 2023.

Les domaines traités sont les effectifs et les postes, les absences et les rémunérations. La formation, les recrutements et la carrière relèvent d'une deuxième phase.

# Parties prenantes

Tableau : Parties prenantes du projet et rôle de chacune

| Acteur | Rôle dans le projet |
|---|---|
| Directrice générale adjointe RH | Commanditaire, préside le comité de pilotage |
| Service Études et Données | Maîtrise d'œuvre : modèle de données, traitements, restitutions |
| Service carrière et paie | Référent des données du SIRH, validation des règles de gestion |
| Service prévention et santé au travail | Utilisateur des bilans d'absentéisme |
| Direction des systèmes d'information | Hébergement de la base, accès au SIRH, sauvegardes |
| Délégué à la protection des données | Avis sur la pseudonymisation et la diffusion |
| Directions opérationnelles | Utilisatrices du tableau de bord, recette des chiffres |

Source : service Études et Données, organisation du projet.

# Organisation

Un comité de pilotage réunit la DGA RH, la DSI et le délégué à la protection des données à trois reprises : validation du cadrage, recette de l'infocentre, bilan du projet. Un point technique hebdomadaire associe le service Études et Données et le service carrière et paie. Chaque restitution passe par une recette menée avec deux directions pilotes, la direction des routes et la direction de l'éducation et des collèges, qui concentrent un tiers des effectifs.

# Livrables

Le projet livre l'infocentre (base PostgreSQL et modèle dbt), les bilans trimestriel et annuel de l'absentéisme, le tableau de bord des directions, le diagnostic territorial, les deux études (prospective et impact) et la synthèse pour la direction. Un guide de passation permet à un second analyste de produire seul le bilan trimestriel.

# Calendrier

Le projet court du 1er septembre au 18 décembre 2026 pour la première phase. Le planning détaillé figure dans `cadrage/planning.md` et le suivi des jalons dans `cadrage/jalons.xlsx`.

Tableau : Jalons de la première phase

| Jalon | Échéance prévue |
|---|---|
| Cadrage validé en comité de pilotage | 15 septembre 2026 |
| Extraction et contrôles qualité opérationnels | 2 octobre 2026 |
| Infocentre recetté | 23 octobre 2026 |
| Bilans 2025 et T3 2026 diffusés | 6 novembre 2026 |
| Tableau de bord ouvert aux directions | 20 novembre 2026 |
| Diagnostic territorial et études présentés | 4 décembre 2026 |
| Synthèse et comité de pilotage de clôture | 18 décembre 2026 |

Source : planning du projet (cadrage/planning.md). Le suivi des dates réalisées figure dans cadrage/jalons.xlsx.

# Risques

Tableau : Risques identifiés et mesures prévues

| Risque | Probabilité | Mesure prévue |
|---|---|---|
| Saisie tardive des arrêts, chiffres du dernier mois instables | Forte | Production à M+1, mesure du délai de saisie dans chaque bilan |
| Écart entre les effectifs de l'infocentre et ceux de la paie | Moyenne | Test de cohérence automatique, rapprochement mensuel avec la paie |
| Réidentification d'agents dans les petites équipes | Moyenne | Seuil de 5 agents, secret secondaire, pseudonymisation |
| Indisponibilité du référent paie | Moyenne | Règles de gestion écrites et validées dès octobre |
| Refus de diffusion par une direction | Faible | Recette préalable avec les directions pilotes |

Source : service Études et Données, analyse des risques du cadrage.

Lecture : la saisie tardive des arrêts est le risque le plus probable ; la production des bilans à M+1 le limite.

# Indicateurs de réussite

Le projet sera jugé réussi si le bilan du troisième trimestre 2026 est diffusé dans les délais, si l'ensemble des tests de l'infocentre passe à chaque chargement et si au moins dix directions consultent le tableau de bord dans le mois qui suit son ouverture.
