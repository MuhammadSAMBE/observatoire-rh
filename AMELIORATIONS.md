# Améliorations issues de la relecture

Relecture du projet du point de vue d'un recruteur exigeant : crédibilité des chiffres, exactitude des affirmations, lisibilité des livrables, reproductibilité.

## Appliquées

| Constat | Correction |
|---|---|
| Pic artificiel de départs à la retraite en 2023 (216, puis 60 par an), visible dans les séries | pyramide initiale stationnaire (loi bêta et éclaircissement au-delà de 62 ans et 9 mois) ; chaîne entièrement relancée |
| Projection des départs fondée sur des taux fixés à la main | taux calés sur les départs observés par âge sur deux ans, publiés dans l'application avec leurs effectifs |
| Deux implémentations de la projection (Python pour la synthèse, R pour Shiny) qui pouvaient diverger | test de concordance automatique entre les deux |
| Affirmations non vérifiables dans les textes (tendance nationale attribuée à Relyens, écarts de recette « relevés », projet QGIS « qui s'ouvre directement », départs qui « doublent ») | phrases retirées ou ramenées à ce que les données montrent |
| Alertes de la synthèse rédigées à l'avance, dont une contredite par les chiffres | alertes calculées à partir des résultats |
| Rupture de série de mars 2025 (congé de maladie ordinaire rémunéré à 90 %) non signalée | mention ajoutée dans l'onglet Méthodologie des bilans et dans la veille |
| Intertitres en gras dans les notes | italique, gras réservé aux chiffres |
| Règles de rédaction vérifiées à la main | script `outils/controle_redaction.py` (tirets longs, symboles, formules, anglicismes, espaces avant la ponctuation, guillemets) sur les sources, les PDF et les classeurs |
| Tests seulement locaux | workflow GitHub Actions qui lance pytest et le contrôle de rédaction à chaque poussée |
| Pas de licence | licence MIT pour le code |
| En-têtes de tableaux coupés en fin de ligne dans les PDF | justification désactivée dans les cellules |
| Fond de carte de l'étude d'impact qui exigeait une clé d'API | tuiles OpenStreetMap ; thème de l'application aligné sur la charte |
| Décompte des tests dbt confondu avec celui des nœuds construits | 33 modèles et 65 tests, chiffres corrigés partout |

## Non appliquées, à envisager

- Ouvrir le projet QGIS dans QGIS et corriger les styles si besoin (impossible ici, `qgis_process` ne répond pas sur la machine).
- Automatiser les captures des deux applications comme celle du tableau de bord.
- Ajouter des tests unitaires dbt (`unit_tests`) sur la consolidation des arrêts, avec des cas limites écrits à la main.
- Publier un tableau de bord consultable en ligne (instance Metabase hébergée branchée sur la base Neon), aujourd'hui montré par des captures.
- Faire relire la note RGPD par un délégué à la protection des données et la note de veille par un gestionnaire RH.
- Remplacer la simulation par une extraction réelle anonymisée, si une collectivité l'accepte, pour éprouver les règles de qualité sur de vraies erreurs.
