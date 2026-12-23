"""Prépare la police de titre du site (Fraunces) à partir de la version variable publiée par Google Fonts.

Fraunces (licence OFL, sans nom réservé) est figée en graisse 600, sans les axes SOFT et WONK, en gardant l'axe de
taille optique ; elle est réduite aux caractères latins utiles et reçoit l'espace fine insécable (U+202F), qu'elle
ne contient pas, comme alias de l'espace insécable. Source Sans 3 (nom réservé « Source ») n'est pas modifiée :
les fichiers WOFF2 sont ceux publiés par Adobe (github.com/adobe-fonts/source-sans, dossier WOFF2/TTF).

Usage : uv run --with fonttools --with brotli python outils/polices_web.py chemin/vers/Fraunces[SOFT,WONK,opsz,wght].ttf
"""

import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SORTIE = Path(__file__).resolve().parents[1] / "charte" / "polices" / "web" / "Fraunces-Titre.woff2"
CARACTERES = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x180))
              + [0x202F, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x20AC, 0x2212])


def preparer(source: Path) -> None:
    police = instancer.instantiateVariableFont(TTFont(source), {"wght": 600, "SOFT": 0, "WONK": 0})
    temporaire = SORTIE.with_suffix(".ttf")
    police.save(temporaire)
    police = TTFont(temporaire, lazy=False)
    espace = police.getBestCmap()[0xA0]
    for table in police["cmap"].tables:
        if table.isUnicode():
            table.cmap[0x202F] = espace
    options = subset.Options()
    options.flavor, options.layout_features, options.name_IDs, options.notdef_outline = "woff2", ["*"], ["*"], True
    decoupe = subset.Subsetter(options)
    decoupe.populate(unicodes=CARACTERES)
    decoupe.subset(police)
    police.save(SORTIE)
    temporaire.unlink()


if __name__ == "__main__":
    preparer(Path(sys.argv[1]))
