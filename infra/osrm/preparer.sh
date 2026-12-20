#!/usr/bin/env bash
# Prépare le graphe routier OSRM (profil voiture) sur l'Hérault et une bande d'environ 10 km
set -euo pipefail
DOSSIER="$(cd "$(dirname "$0")/../.." && pwd)/.cache/osm"
mkdir -p "$DOSSIER"
cd "$DOSSIER"
IMAGE=ghcr.io/project-osrm/osrm-backend:latest
if [ ! -f languedoc-roussillon.osm.pbf ]; then
  curl -L -o languedoc-roussillon.osm.pbf https://download.geofabrik.de/europe/france/languedoc-roussillon-latest.osm.pbf
fi
osmium extract -b 2.38,43.06,4.35,44.12 languedoc-roussillon.osm.pbf -o herault.osm.pbf --overwrite
docker run --rm -v "$DOSSIER:/data" "$IMAGE" osrm-extract -p /opt/car.lua /data/herault.osm.pbf
docker run --rm -v "$DOSSIER:/data" "$IMAGE" osrm-partition /data/herault.osrm
docker run --rm -v "$DOSSIER:/data" "$IMAGE" osrm-customize /data/herault.osrm
