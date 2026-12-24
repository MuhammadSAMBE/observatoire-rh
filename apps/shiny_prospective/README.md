# Application de prospective (R Shiny)

Projection sur dix ans des départs à la retraite, de la pyramide des âges et de la masse salariale de l'emploi permanent, avec des scénarios réglables (propension au départ, taux de remplacement, GVT, effet de noria, point d'indice, taux CNRACL après 2028).

Lancement depuis la racine du dépôt : `make shiny`, ou dans R :

```r
shiny::runApp("apps/shiny_prospective")
```

Paquets nécessaires : `shiny`, `bslib`, `ggplot2`, `jsonlite` (versions figées dans `manifest.json`).

Les fichiers de `donnees/` sont produits par `make etudes` (`observatoire.exports`) : cohortes par âge, sexe et catégorie (cellules de moins de 5 agents fusionnées avec l'âge voisin), taux de départ observés par âge, base de masse salariale 2025, taux CNRACL. Aucune donnée individuelle.

`R/projection.R` reprend exactement la méthode de `src/observatoire/prospective.py` ; le test `tests/test_prospective.py` vérifie que les deux donnent les mêmes résultats.

Publication sur Posit Connect Cloud : voir `DEPLOIEMENT.md`. Après toute modification de l'application ou de ses données, régénérer `manifest.json` avec `make manifeste`.

Les polices (Source Sans 3 et Public Sans, licence OFL) sont dans `www/polices/`, copiées depuis la charte par `observatoire.charte`.
