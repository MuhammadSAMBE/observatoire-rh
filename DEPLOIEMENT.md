# Déploiement

Quatre publications sont possibles, toutes gratuites. Seules les deux premières sont nécessaires pour la candidature. Chaque étape se fait sur tes comptes ; aucune ne demande de modifier le code, sauf le report des adresses obtenues.

Avant toute publication, vérifier que les fichiers personnels restent hors du dépôt :

```
git status --ignored | grep -E "CV_|Analyste|EXPLICATIONS|candidature|\.env$"
```

Ils doivent apparaître dans la rubrique des fichiers ignorés, jamais dans les fichiers suivis.

## 1. Dépôt GitHub et portfolio (GitHub Pages)

1. Sur github.com, créer un dépôt public nommé `observatoire-rh`, sans README ni licence (le dépôt local les contient déjà).
2. Dans `site/_quarto.yml`, remplacer les deux occurrences de `NOM-UTILISATEUR` par ton identifiant GitHub, puis commiter :
   ```
   git commit -am "Renseigner l'adresse du portfolio"
   ```
3. Relier et pousser :
   ```
   git remote add origin https://github.com/NOM-UTILISATEUR/observatoire-rh.git
   git push -u origin main
   ```
4. Sur GitHub, ouvrir Settings, puis Pages, et choisir « GitHub Actions » comme source.
5. Ouvrir l'onglet Actions : le workflow « Publier le portfolio » se lance à chaque poussée sur `main`. Au bout de deux à trois minutes, le site est en ligne à l'adresse `https://NOM-UTILISATEUR.github.io/observatoire-rh/`.

Le workflow ne fait que le rendu Quarto : il n'a besoin ni de la base, ni de Python, ni de R, car les livrables sont déjà dans le dépôt.

## 2. Étude d'impact (Streamlit Community Cloud)

1. Se connecter sur https://share.streamlit.io avec le compte GitHub.
2. Choisir « Create app », puis « Deploy a public app from GitHub ».
3. Renseigner : dépôt `NOM-UTILISATEUR/observatoire-rh`, branche `main`, fichier principal `apps/streamlit_impact/app.py`.
4. Dans « Advanced settings », choisir Python 3.12. Aucun secret n'est nécessaire.
5. Choisir une adresse (par exemple `observatoire-rh-impact`) et lancer le déploiement. Streamlit installe les dépendances de `apps/streamlit_impact/requirements.txt`.
6. Reporter l'adresse obtenue dans `site/applications.qmd`, à la place de la mention « à compléter », puis commiter et pousser.

## 3. Application de prospective (shinyapps.io)

1. Créer un compte gratuit sur https://www.shinyapps.io et choisir un nom de compte.
2. Dans le tableau de bord, ouvrir Account, puis Tokens, puis « Show » : copier la commande `rsconnect::setAccountInfo(...)` affichée.
3. Dans R, à la racine du dépôt :
   ```r
   rsconnect::setAccountInfo(name = "...", token = "...", secret = "...")
   rsconnect::deployApp("apps/shiny_prospective", appName = "prospective-rh")
   ```
4. Le déploiement prend quelques minutes. L'adresse est de la forme `https://NOM-COMPTE.shinyapps.io/prospective-rh/`.
5. Reporter l'adresse dans `site/applications.qmd`, commiter et pousser.

Le jeton ne doit jamais être commité : `rsconnect/` est exclu par `.gitignore`.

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

Vérifier, depuis un navigateur en navigation privée, que le portfolio s'affiche, que les liens de téléchargement fonctionnent et que les deux applications répondent. Les applications gratuites se mettent en veille après une période d'inactivité : le premier chargement peut prendre trente secondes.
