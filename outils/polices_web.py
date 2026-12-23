"""Prépare la police de titre du site à partir de sa version variable publiée par Google Fonts (github.com/google/fonts).

La police (licence OFL, sans nom réservé) est limitée aux graisses 600 à 700, réduite aux caractères latins utiles et
reçoit l'espace fine insécable (U+202F), qu'elle ne contient pas, comme alias de l'espace insécable. Source Sans 3
(nom réservé « Source ») n'est pas modifiée : les fichiers WOFF2 sont ceux publiés par Adobe
(github.com/adobe-fonts/source-sans, dossier WOFF2/TTF).

Usage : uv run --with fonttools --with brotli python outils/polices_web.py "Public Sans" chemin/vers/PublicSans[wght].ttf
"""

import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

WEB = Path(__file__).resolve().parents[1] / "charte" / "polices" / "web"
# axes figés ou limités, par police
AXES = {
    "Public Sans": {"wght": (600, 700)},
    "Archivo": {"wght": (600, 700), "wdth": 100},
}
CARACTERES = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x180))
              + [0x202F, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x20AC, 0x2212])


def fichier(nom: str) -> Path:
    return WEB / f"{nom.replace(' ', '')}-Titre.woff2"


def preparer(nom: str, source: Path) -> Path:
    sortie = fichier(nom)
    police = instancer.instantiateVariableFont(TTFont(source), AXES[nom])
    temporaire = sortie.with_suffix(".ttf")
    police.save(temporaire)
    police = TTFont(temporaire, lazy=False)
    cmap = police.getBestCmap()
    if 0x202F not in cmap:
        for table in police["cmap"].tables:
            if table.isUnicode():
                table.cmap[0x202F] = cmap[0xA0]
    options = subset.Options()
    options.flavor, options.layout_features, options.name_IDs, options.notdef_outline = "woff2", ["*"], ["*"], True
    decoupe = subset.Subsetter(options)
    decoupe.populate(unicodes=CARACTERES)
    decoupe.subset(police)
    police.save(sortie)
    temporaire.unlink()
    return sortie


if __name__ == "__main__":
    chemin = preparer(sys.argv[1], Path(sys.argv[2]))
    print(chemin, chemin.stat().st_size, "octets")
