# Étude d'impact (Streamlit)

Simulation du regroupement de sites sur un site d'accueil (existant ou candidat) et d'une extension du télétravail : temps et distance de trajet, agents dont le trajet s'allonge, kilomètres, émissions et coûts de déplacement, carte par commune de résidence. Un second onglet montre comment mesurer le lien entre durée de trajet et absentéisme, à catégorie identique ; ce lien a été introduit dans la simulation.

Lancement depuis la racine du dépôt : `make streamlit`, ou :

```
uv run streamlit run apps/streamlit_impact/app.py
```

L'application se lance depuis la racine, comme sur Streamlit Community Cloud, pour que le thème de `.streamlit/config.toml` (racine du dépôt) soit lu.

Les fichiers de `donnees/` sont produits par `make etudes` : flux domicile-travail arrondis aléatoirement à un multiple de 5, matrice des temps de trajet OSRM, sites géocodés par la BAN, communes, absentéisme par tranche de trajet (cellules d'au moins 5 agents). Aucune donnée individuelle.

Paramètres par défaut : 205 jours travaillés, 0,218 kgCO2e par kilomètre (ordre de grandeur ADEME pour une voiture particulière), 0,636 euro par kilomètre (barème fiscal, 5 CV), 80 % des trajets en voiture.

Publication sur Streamlit Community Cloud : voir `DEPLOIEMENT.md` (dépendances figées dans `requirements.txt`, thème dans `.streamlit/config.toml` à la racine, police des titres dans `static/`).
