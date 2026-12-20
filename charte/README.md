# Charte graphique

Ce dossier est la seule référence du style visuel des rendus de l'observatoire : classeurs Excel, notes PDF, cartes, projet QGIS, tableau de bord Metabase, applications Shiny et Streamlit, site portfolio. Le logo du Département n'est pas utilisé : la collectivité est fictive et chaque rendu porte la mention « Département fictif ».

| Fichier | Contenu |
|---|---|
| `charte.yml` | couleurs, ordre des séries, dégradé des cartes, polices, contrastes vérifiés |
| `typst/` | gabarit des notes administratives (PDF) |
| `polices/` | Source Sans 3, licence OFL |

## Couleurs

| Rôle | Nom | Usage |
|---|---|---|
| Dominante | prune | titres, en-têtes, éléments principaux, première série des graphiques |
| Secondaire | vert d'eau | deuxième série des graphiques, mise en valeur ; jamais en texte sur fond blanc |
| Secondaire éclaircie | vert d'eau clair | fond des en-têtes de tableaux et des encadrés, sous un texte foncé |
| Appoint | anis | quelques touches (une série secondaire) ; jamais en texte |
| Neutres | texte, gris foncé, gris, gris clair, fond, blanc | texte courant ; sources et notes ; axes et filets ; bordures et quadrillage ; fonds neutres |

Contrastes (WCAG 2.1) : prune sur blanc 7,2:1, texte sur vert d'eau clair 11,7:1, gris foncé sur blanc 7,0:1. Le vert d'eau (1,9:1) et l'anis (1,9:1) ne servent qu'aux aplats, aux traits et aux symboles. `tests/test_charte.py` vérifie ces seuils.

Les cartes utilisent un dégradé à une seule teinte, du rose très clair au prune foncé, de luminosité strictement décroissante : l'ordre des classes reste lisible pour les personnes daltoniennes et à l'impression en niveaux de gris. Quand une carte oppose deux catégories (taux élevé ou non), elle associe le prune, foncé, et le vert d'eau, clair, qui se distinguent par la luminosité autant que par la teinte.

## Mise en forme

Le style suit les publications statistiques des collectivités, de l'INSEE et de la DREES : pas de tuiles de chiffres clés, pas de bandeaux en majuscules, pas de bordures colorées.

- Classeurs Excel : titre simple, tableaux numérotés (« Tableau 1 : ... ») à bordures fines et en-tête vert d'eau clair, source et note de lecture sous chaque tableau, graphiques Excel classiques numérotés, données des graphiques dans le dernier onglet. Module `observatoire.excel`.
- Notes PDF : note administrative (émetteur, De, À, Objet, Date, référence), parties numérotées, texte en paragraphes, tableaux et graphiques numérotés avec leur source, « Page n sur N » en pied de page. Dans le Markdown, un paragraphe « Tableau : titre » ou « Graphique : titre » numérote l'élément qui suit ; un paragraphe « Source : ... », « Note : ... » ou « Lecture : ... » s'affiche en mention sous l'élément.
- Graphiques : axes gauche et bas seulement, quadrillage horizontal gris clair, titre hors de l'image.
- Polices : Source Sans 3 partout, Arial dans les classeurs Excel.

## Lecture de la charte par les rendus

Les programmes Python lisent `charte.yml` par `observatoire.charte`. Le gabarit Typst reçoit les couleurs au moment du rendu (`observatoire.notes_rendu`). Les rendus qui ne lisent pas le YAML reçoivent des fichiers dérivés, régénérés par :

```
uv run python -m observatoire.charte
```

| Fichier dérivé | Utilisé par |
|---|---|
| `site/couleurs.scss` | thème du site Quarto (`site/charte.scss`) |
| `apps/streamlit_impact/.streamlit/config.toml` | thème de l'application Streamlit |
| `apps/streamlit_impact/donnees/charte.json`, `apps/shiny_prospective/donnees/charte.json` | couleurs des graphiques et des cartes des applications, déployées hors du dépôt |

`tests/test_charte.py` échoue si un fichier dérivé n'est plus à jour ou si une couleur est écrite en dur ailleurs que dans `charte.yml`.

Limite : l'interface de Metabase (boutons, en-têtes de tableaux) garde ses couleurs par défaut, que la version libre ne permet pas de modifier ; seules les séries, les cartes et la collection suivent la charte.
