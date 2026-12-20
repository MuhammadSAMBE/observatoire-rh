# Portfolio Quarto

`make site` (ou `quarto render` dans ce dossier) produit le site dans `_site/`. Avant le rendu, `preparer.py` copie dans `fichiers/` les livrables proposés au téléchargement et dans `polices/` la police Source Sans 3 ; ces deux dossiers ne sont pas versionnés.

Le thème `charte.scss` applique la charte (`charte/charte.yml`) ; ses couleurs viennent du fichier généré `couleurs.scss`. Le workflow `.github/workflows/site.yml` publie le site sur GitHub Pages à chaque poussée sur `main`.

L'adresse du portfolio est renseignée dans `_quarto.yml`. Les adresses des applications sont à reporter dans `applications.qmd` après leur déploiement.
