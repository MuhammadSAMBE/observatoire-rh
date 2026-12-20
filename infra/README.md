# Infrastructure

| Fichier | Rôle |
|---|---|
| `../docker-compose.yml` | services `base` (PostgreSQL 17 et PostGIS 3.5, port 5433), `metabase` (port 3000), `geojson` (nginx qui sert le fond des territoires à Metabase), `osrm` (profil `trajets`, port 5001) |
| `postgres/init/01_init.sql` | extension PostGIS, base applicative de Metabase, schémas `brut`, `referentiel`, `qualite` |
| `osrm/preparer.sh` | téléchargement de l'extrait OpenStreetMap Languedoc-Roussillon (Geofabrik), découpe sur l'Hérault avec osmium, préparation MLD |
| `creer_env.sh` | création du fichier `.env` à partir de `.env.example`, avec une clé de pseudonymisation et des mots de passe PostgreSQL et Metabase aléatoires |

L'image PostGIS officielle n'existant pas pour les processeurs ARM, le service `base` utilise `imresamu/postgis`, construite sur la même base. Le port 5433 évite un conflit avec un PostgreSQL local.
