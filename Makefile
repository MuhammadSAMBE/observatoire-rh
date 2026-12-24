# Observatoire RH : commandes principales. `make tout` reconstruit l'ensemble des livrables.
SHELL := /bin/bash
UV := uv run
DBT := cd dbt && set -a && source ../.env && set +a && uv run dbt
PY := $(UV) python -m observatoire

.PHONY: aide installer charte base trajets donnees infocentre bilans notes tableau-de-bord territoire etudes site tests controle shiny manifeste streamlit bilan-trimestriel publier-base tout arreter

aide:
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-18s %s\n", $$1, $$2}'

installer: ## Installer l'environnement Python et créer le fichier .env
	uv sync
	test -f .env || bash infra/creer_env.sh

charte: ## Régénérer les fichiers dérivés de charte/charte.yml (thème du site, Streamlit, applications)
	$(PY).charte

base: ## Démarrer PostgreSQL/PostGIS et Metabase (Docker)
	docker compose up -d base metabase geojson
	@until docker compose exec -T base pg_isready -q -U analyste -d observatoire; do sleep 1; done

trajets: ## Préparer OSRM sur l'extrait OpenStreetMap de l'Hérault et recalculer la matrice des temps de trajet
	bash infra/osrm/preparer.sh
	docker compose --profile trajets up -d osrm
	$(PY).trajets

donnees: ## Extraire l'open data, simuler, contrôler et charger l'extraction SIRH
	$(PY).pipeline

infocentre: ## Construire et tester l'infocentre (dbt build) puis générer sa documentation
	$(DBT) build --profiles-dir .
	$(DBT) docs generate --profiles-dir . --static
	mkdir -p livrables/dbt_docs
	cp dbt/target/static_index.html livrables/dbt_docs/index.html

bilans: ## Produire les bilans d'absentéisme (classeurs Excel trimestriel et annuel)
	$(PY).bilans

etudes: ## Exporter les jeux agrégés (open data, applications Shiny et Streamlit, diagnostic organisationnel)
	$(PY).exports

territoire: ## Diagnostic territorial : GeoPackage, projet QGIS, cartes
	$(PY).territoire

notes: ## Produire les notes PDF (bilans, synthèse, cadrage, veille, RGPD, passation)
	$(PY).notes

tableau-de-bord: ## Créer le tableau de bord Metabase par l'API et exporter les captures
	$(PY).metabase

tests: ## Lancer les tests pytest
	$(UV) pytest

controle: ## Contrôler la typographie et le vocabulaire de tous les fichiers rédigés
	$(UV) python outils/controle_redaction.py

shiny: ## Lancer l'application de prospective (R Shiny) sur http://127.0.0.1:8502
	cd apps/shiny_prospective && Rscript -e 'shiny::runApp(".", port = 8502, launch.browser = TRUE)'

manifeste: ## Écrire apps/shiny_prospective/manifest.json pour Posit Connect Cloud, après toute modification de l'application
	cd apps/shiny_prospective && Rscript -e 'rsconnect::writeManifest(appDir = ".", appPrimaryDoc = "app.R")'

streamlit: ## Lancer l'étude d'impact (Streamlit) sur http://localhost:8501, depuis la racine comme sur Community Cloud
	$(UV) streamlit run apps/streamlit_impact/app.py

bilan-trimestriel: donnees infocentre bilans notes tests ## Produire le bilan trimestriel (voir le guide de passation)

publier-base: ## Copier les vues de diffusion vers la base hébergée (PUBLICATION_URL dans .env)
	$(PY).publication

site: charte ## Générer le portfolio Quarto
	cd site && quarto render

tout: base donnees infocentre bilans territoire etudes notes tableau-de-bord tests site ## Tout reconstruire (hors OSRM)

arreter: ## Arrêter les conteneurs
	docker compose --profile trajets down
