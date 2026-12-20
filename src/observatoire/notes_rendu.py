"""Rendu des notes PDF : Markdown, gabarit Typst de la charte, Quarto.

Conventions de rédaction reconnues dans le Markdown, chacune sur un paragraphe d'une ligne :
- « Tableau : titre » ou « Graphique : titre » avant l'élément : titre numéroté automatiquement ;
- « Source : ... », « Sources : ... », « Champ : ... », « Note : ... », « Lecture : ... » après l'élément : mention en petit.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import yaml

from observatoire.charte import COLLECTIVITE, COULEURS, POLICE, SERVICE
from observatoire.config import RACINE

GABARITS = RACINE / "charte" / "typst"
LEGENDE = re.compile(r"^(Tableau|Graphique) : (.+)$", re.S)
MENTION = re.compile(r"^(Sources?|Champ|Note|Lecture|Méthode|Périmètre) : .+", re.S)


def _brut(code: str) -> str:
    return f"```{{=typst}}\n{code}\n```"


def baliser(contenu: str) -> str:
    """Encadre les titres de tableaux et de graphiques et les mentions par les fonctions du gabarit Typst."""
    blocs, mentions = [], []

    def vider() -> None:
        # les mentions consécutives (source, note, lecture) forment un seul bloc
        if mentions:
            blocs.append(_brut("#mention[") + "\n\n" + "\n\n".join(mentions) + "\n\n" + _brut("]"))
            mentions.clear()

    for bloc in contenu.split("\n\n"):
        texte = bloc.strip()
        if "\n" not in texte and MENTION.match(texte):
            mentions.append(texte)
            continue
        vider()
        if "\n" not in texte and (m := LEGENDE.match(texte)):
            blocs.append(f'{_brut(f"#legende(\"{m.group(1).lower()}\")[")}\n\n{m.group(2)}\n\n{_brut("]")}')
        else:
            blocs.append(bloc)
    vider()
    return "\n\n".join(blocs)


def rendre(contenu: str, entete: dict, chemin_pdf: Path) -> Path:
    """Écrit un .qmd temporaire à côté du PDF cible puis le rend en Typst avec la charte."""
    chemin_pdf.parent.mkdir(parents=True, exist_ok=True)
    source = chemin_pdf.with_suffix(".qmd")
    meta = {
        "service": SERVICE,
        "collectivite": COLLECTIVITE,
        **entete,
        "charte": {nom: valeur.lstrip("#") for nom, valeur in COULEURS.items()},
        "police": POLICE,
        "format": {"typst": {
            "template-partials": [os.path.relpath(GABARITS / f, source.parent) for f in ("typst-template.typ", "typst-show.typ")],
            "font-paths": [os.path.relpath(RACINE / "charte" / "polices", source.parent)],
            "papersize": "a4",
            "keep-typ": False,
        }},
        "lang": "fr",
    }
    source.write_text("---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n\n" + baliser(contenu),
                      encoding="utf-8")
    resultat = subprocess.run(["quarto", "render", source.name, "--to", "typst"], cwd=source.parent,
                              capture_output=True, text=True)
    if resultat.returncode != 0:
        raise RuntimeError(resultat.stderr[-3000:])
    source.unlink()
    for reste in source.parent.glob(f"{source.stem}_files"):
        shutil.rmtree(reste, ignore_errors=True)
    return chemin_pdf


def nombre_pages(chemin_pdf: Path) -> int:
    texte = chemin_pdf.read_bytes()
    return texte.count(b"/Type /Page") - texte.count(b"/Type /Pages") or texte.count(b"/Type/Page") - texte.count(b"/Type/Pages")
