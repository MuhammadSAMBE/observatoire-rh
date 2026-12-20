# Infocentre dbt

Projet `observatoire_rh` (dbt-postgres). Le profil lit la connexion dans les variables d'environnement du fichier `.env` ; `make infocentre` les charge, construit les modèles, lance les tests et génère la documentation statique (`livrables/dbt_docs/index.html`).

| Couche | Schéma | Matérialisation | Contenu |
|---|---|---|---|
| staging | `staging` | vues | typage, écart des lignes bloquantes du contrôle qualité |
| intermédiaire | `intermediaire` | tables | calendrier, présence mensuelle, arrêts consolidés, absences par mois |
| marts | `marts` | tables | dimensions et faits des univers Effectifs, Absences, Rémunérations |
| diffusion | `diffusion` | vues | agrégats publiables, secret statistique appliqué |

Variables : `debut_periode`, `fin_periode`, `seuil_secret` (5).

Macros : `lignes_ecartees` (anti-jointure sur `qualite.anomalies`), `jours_communs` (intersection de deux intervalles de dates), `secret`, `tranche_age`, et les tests génériques `positif`, `combinaison_unique`, `entre`.

Tests singuliers (`tests/`) : jours d'absence jamais supérieurs aux jours de présence, absence de chevauchement entre arrêts consolidés, secret statistique dans la diffusion, cohérence entre effectifs et paie (avertissement : les lignes de paie écartées par le contrôle qualité créent un écart attendu).

Commandes utiles depuis ce dossier, après `set -a; source ../.env; set +a` :

```
uv run dbt build --profiles-dir .
uv run dbt build --profiles-dir . --select marts.absences+
uv run dbt docs serve --profiles-dir .
```
