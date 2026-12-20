#!/usr/bin/env bash
# Crée le fichier .env à partir du modèle, avec une clé de pseudonymisation et des mots de passe PostgreSQL et Metabase aléatoires
set -euo pipefail
cd "$(dirname "$0")/.."
CLE="$(openssl rand -hex 32)"
MDP="$(openssl rand -hex 12)Rh7"
MDP_PG="$(openssl rand -hex 24)"
sed -e "s/remplacer-par-une-cle-aleatoire/${CLE}/" -e "s/^PG_MOT_DE_PASSE=a-definir$/PG_MOT_DE_PASSE=${MDP_PG}/" -e "s/^METABASE_ADMIN_MOT_DE_PASSE=a-definir$/METABASE_ADMIN_MOT_DE_PASSE=${MDP}/" .env.example > .env
echo ".env créé"
