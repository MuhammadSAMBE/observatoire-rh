# Déploiement

Quatre publications sont possibles, toutes gratuites. Les trois premières suffisent pour la candidature. Chaque étape se fait sur tes comptes ; aucune ne demande de modifier le code, sauf le report des adresses obtenues.

Avant toute publication, vérifier que les fichiers personnels restent hors du dépôt :

```
git status --ignored | grep -E "CV_|Analyste|EXPLICATIONS|candidature|\.env$"
```

Ils doivent apparaître dans la rubrique des fichiers ignorés, jamais dans les fichiers suivis.

## 1. Portfolio (GitHub Pages)

Le dépôt public est `MuhammadSAMBE/observatoire-rh` et Pages utilise « GitHub Actions » comme source (Settings, puis Pages). Le workflow « Publier le portfolio » se lance à chaque poussée sur `main` et publie le site en deux à trois minutes à l'adresse https://muhammadsambe.github.io/observatoire-rh/.

Le workflow ne fait que le rendu Quarto : il n'a besoin ni de la base, ni de Python, ni de R, car les livrables et les visuels sont déjà dans le dépôt.

## 2. Étude d'impact (Streamlit Community Cloud)

L'application ne lit que les fichiers agrégés de `apps/streamlit_impact/donnees/`. Elle n'a besoin d'aucun secret.

Ce que Streamlit Community Cloud attend, et où cela se trouve :

- les dépendances, figées en `==`, dans `apps/streamlit_impact/requirements.txt` : il est cherché d'abord à côté de `app.py`, donc il l'emporte sur le `uv.lock` de la racine ;
- le thème dans `.streamlit/config.toml` **à la racine du dépôt**, car la plateforme lance l'application depuis la racine (fichier produit par `observatoire.charte`, à ne pas modifier à la main) ;
- la police des titres dans `apps/streamlit_impact/static/`, servie grâce à `server.enableStaticServing`.

Étapes :

1. Se connecter sur https://share.streamlit.io avec le compte GitHub.
2. Choisir « Create app », puis « Yup, I have an app ».
3. Renseigner le dépôt `MuhammadSAMBE/observatoire-rh`, la branche `main` et le fichier `apps/streamlit_impact/app.py`.
4. Choisir l'adresse dans « App URL », par exemple `observatoire-rh-impact`.
5. Dans « Advanced settings », choisir Python 3.12 et laisser les secrets vides.
6. Lancer « Deploy ». L'installation prend quelques minutes.

Pour tester localement dans les mêmes conditions : `make streamlit` (lancement depuis la racine).

## 3. Application de prospective (Posit Connect Cloud)

L'application ne lit que les fichiers agrégés de `apps/shiny_prospective/donnees/`. Elle n'a besoin d'aucun secret.

Posit Connect Cloud installe R et les paquets décrits dans `apps/shiny_prospective/manifest.json`, placé à côté de `app.R`. Ce fichier liste aussi les fichiers de l'application avec leur empreinte : il faut le régénérer après toute modification de l'application ou de ses données, puis le commiter.

```
make manifeste
```

Le test `tests/test_deploiement.py` échoue si le manifeste ne correspond plus aux fichiers.

Étapes :

1. Se connecter sur https://connect.posit.cloud avec le compte GitHub, puis autoriser l'application GitHub de Posit sur le dépôt `observatoire-rh` (l'offre gratuite n'accepte que les dépôts publics).
2. Choisir « Publish », puis « Shiny ».
3. Choisir le dépôt `MuhammadSAMBE/observatoire-rh` et la branche `main`.
4. Dans « Primary file », choisir `apps/shiny_prospective/app.R`.
5. Lancer « Publish ». L'adresse est de la forme `https://[identifiant].share.connect.posit.cloud`.

## Reporter les adresses sur le portfolio

Les deux adresses se renseignent dans un seul fichier, `site/_applications.yml` (champs `impact` et `prospective`). Tant qu'une adresse est vide, le bouton « Ouvrir l'application » ne s'affiche pas. Après modification, commiter et pousser sur `main` : le portfolio est republié automatiquement.

## 4. Base hébergée (Neon ou Supabase, facultatif)

Cette étape publie les quatre vues de diffusion (données agrégées, secret statistique vérifié avant envoi) dans une base PostgreSQL en ligne, pour qu'un outil de visualisation hébergé puisse s'y connecter. Les tables détaillées, même pseudonymisées, ne sont jamais envoyées.

Avec Neon :

1. Créer un compte sur https://neon.tech, puis un projet `observatoire-rh` dans la région « AWS Europe Central 1 (Frankfurt) ».
2. Dans « Connection Details », copier la chaîne de connexion (format `postgresql://utilisateur:mot-de-passe@hote/neondb?sslmode=require`).

Avec Supabase :

1. Créer un projet sur https://supabase.com dans la région Europe (Francfort ou Paris).
2. Dans Project Settings, puis Database, copier la chaîne de connexion « Session pooler ».

Dans les deux cas :

3. Ajouter la ligne `PUBLICATION_URL=...` au fichier `.env` (jamais dans `.env.example`).
4. Lancer `make base` puis `make publier-base`. La commande affiche le nombre de lignes publiées par vue.

## Après la publication

Vérifier, depuis un navigateur en navigation privée, que le portfolio s'affiche, que les liens de téléchargement fonctionnent et que les deux applications répondent. Les applications gratuites se mettent en veille après une période d'inactivité : le premier chargement peut prendre une minute.
