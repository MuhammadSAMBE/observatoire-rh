# Portfolio Quarto

`make site` (ou `quarto render` dans ce dossier) produit le site dans `_site/`. Avant le rendu, `preparer.py` copie dans `fichiers/` les livrables proposés au téléchargement, dans `polices/` les polices web de `charte/polices/web/` et dans `visuels/` les images de `livrables/site/` (produites par `outils/visuels_site.py`) ; ces trois dossiers ne sont pas versionnés.

Le thème `charte.scss` applique la charte (`charte/charte.yml`) ; ses couleurs viennent du fichier généré `couleurs.scss`. Les filtres de `filtres/` gèrent les boutons des applications, les espaces fines et le titre des pages. Le workflow `.github/workflows/site.yml` publie le site sur GitHub Pages à chaque poussée sur `main`.

Pages : l'accueil, `realisations/` (une page par réalisation et un sommaire), `cartes.qmd`, `applications.qmd` et `a-propos.qmd`. Les anciennes adresses (projet, livrables, méthode, limites, téléchargements) redirigent vers les nouvelles pages.

L'adresse du portfolio est renseignée dans `_quarto.yml`. Les adresses des applications se renseignent dans `_applications.yml`, seul fichier à modifier après leur déploiement : tant qu'une adresse est vide, ses boutons ne s'affichent pas.
