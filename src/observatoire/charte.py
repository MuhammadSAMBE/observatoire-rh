"""Charte graphique : lecture de charte/charte.yml, style des graphiques, formats français et fichiers dérivés.

charte/charte.yml est la seule référence des couleurs et des polices. Les rendus Python l'importent d'ici ; les rendus
qui ne peuvent pas lire le YAML (thème du site, configuration Streamlit, applications déployées hors du dépôt) reçoivent
des fichiers dérivés écrits par `python -m observatoire.charte`, dont tests/test_charte.py vérifie la synchronisation.
"""

import json
from functools import lru_cache
from pathlib import Path

import matplotlib
import yaml
from matplotlib import font_manager

from observatoire.config import RACINE

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

DOSSIER_CHARTE = RACINE / "charte"
CHARTE = yaml.safe_load((DOSSIER_CHARTE / "charte.yml").read_text(encoding="utf-8"))
COULEURS: dict[str, str] = CHARTE["couleurs"]
PRUNE, PRUNE_FONCE = COULEURS["prune"], COULEURS["prune_fonce"]
VERT_EAU, VERT_EAU_CLAIR, ANIS = COULEURS["vert_eau"], COULEURS["vert_eau_clair"], COULEURS["anis"]
TEXTE, GRIS_FONCE, GRIS, GRIS_CLAIR = COULEURS["texte"], COULEURS["gris_fonce"], COULEURS["gris"], COULEURS["gris_clair"]
FOND, BLANC = COULEURS["fond"], COULEURS["blanc"]
SERIES: list[str] = [COULEURS[nom] for nom in CHARTE["series"]]
DEGRADE: list[str] = CHARTE["degrade"]
POLICE, POLICE_EXCEL, POLICE_TITRE = CHARTE["polices"]["texte"], CHARTE["polices"]["excel"], CHARTE["polices"]["titre"]
COLLECTIVITE, SERVICE = CHARTE["collectivite"], CHARTE["service"]
POLICES = DOSSIER_CHARTE / "polices"


def degrade(n: int) -> list[str]:
    """Classes ordonnées du dégradé prune : la teinte la plus claire est réservée aux cartes à cinq classes,
    pour que la première classe se distingue toujours du fond et des zones non diffusées."""
    if n == 5:
        return DEGRADE
    if n == 4:
        return DEGRADE[1:]
    if n == 3:
        return [DEGRADE[1], DEGRADE[3], DEGRADE[4]]
    if n == 2:
        return [DEGRADE[1], DEGRADE[3]]
    raise ValueError(f"dégradé prévu pour 2 à 5 classes, pas {n}")


def sans_diese(couleur: str) -> str:
    """Code hexadécimal sans dièse, pour openpyxl."""
    return couleur.lstrip("#").upper()


def luminance(couleur: str) -> float:
    def lineaire(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lineaire(int(couleur.lstrip("#")[i:i + 2], 16)) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(premier_plan: str, arriere_plan: str) -> float:
    """Rapport de contraste WCAG 2.1 entre deux couleurs."""
    clair, sombre = sorted((luminance(premier_plan), luminance(arriere_plan)), reverse=True)
    return (clair + 0.05) / (sombre + 0.05)


@lru_cache
def appliquer_style() -> None:
    """Graphiques sobres : axes gauche et bas seulement, quadrillage horizontal léger, pas de titre dans l'image
    (le titre numéroté figure dans le document)."""
    for f in POLICES.glob("*.ttf"):
        font_manager.fontManager.addfont(str(f))
    plt.rcParams.update({
        "font.family": POLICE, "font.size": 9, "text.color": TEXTE, "axes.edgecolor": GRIS, "axes.labelcolor": TEXTE,
        "axes.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 9.5,
        "axes.titleweight": "normal", "axes.titlelocation": "left", "axes.titlecolor": TEXTE,
        "xtick.color": TEXTE, "ytick.color": TEXTE, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "ytick.major.size": 0, "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRIS_CLAIR, "grid.linewidth": 0.6,
        "axes.axisbelow": True, "figure.dpi": 150, "savefig.bbox": "tight", "savefig.dpi": 200,
        "axes.prop_cycle": matplotlib.cycler(color=SERIES), "legend.frameon": False, "legend.fontsize": 8.5,
        "axes.formatter.use_locale": False, "hatch.color": GRIS,
    })


def nombre(x: float, decimales: int = 0) -> str:
    """Format français : espace insécable pour les milliers, virgule décimale."""
    texte = f"{x:,.{decimales}f}".replace(",", "\u202f").replace(".", ",")
    return texte


def pourcent(x: float, decimales: int = 1) -> str:
    return f"{nombre(100 * x, decimales)}\u00a0%"


# Pages HTML produites par la chaîne (rapport de contrôle qualité)
CSS = f"""
body {{ font-family: '{POLICE}', Arial, sans-serif; color: {TEXTE}; background: {BLANC}; margin: 0; line-height: 1.5; }}
main {{ max-width: 960px; margin: 0 auto; padding: 40px 32px 56px; }}
.entete {{ font-size: .9rem; color: {GRIS_FONCE}; border-bottom: 1px solid {GRIS_CLAIR}; padding-bottom: 8px; margin-bottom: 28px; }}
h1 {{ color: {PRUNE}; font-weight: 600; font-size: 1.6rem; margin: 0 0 .3rem; }}
h2 {{ color: {PRUNE}; font-weight: 600; font-size: 1.15rem; margin-top: 2rem; }}
.chapeau {{ color: {GRIS_FONCE}; margin-top: 0; }}
.titre-tableau {{ font-weight: 600; margin: 1.4rem 0 .4rem; }}
table {{ border-collapse: collapse; width: 100%; font-size: .9rem; }}
th {{ background: {VERT_EAU_CLAIR}; color: {TEXTE}; text-align: left; padding: 5px 7px; font-weight: 600;
      border: 1px solid {GRIS_CLAIR}; }}
td {{ border: 1px solid {GRIS_CLAIR}; padding: 4px 7px; vertical-align: top; }}
td.n, th.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
.source {{ font-size: .82rem; color: {GRIS_FONCE}; margin: .35rem 0 0; }}
.bloquante {{ color: {PRUNE}; font-weight: 600; }}
code {{ font-size: .88em; }}
"""


# Fichiers dérivés, pour les rendus qui ne lisent pas le YAML

AVERTISSEMENT = "Fichier généré depuis charte/charte.yml par `python -m observatoire.charte` : ne pas modifier."


def _scss_site() -> str:
    variables = "\n".join(f"${nom.replace('_', '-')}: {valeur};" for nom, valeur in COULEURS.items())
    degrade_scss = "\n".join(f"$degrade-{i + 1}: {c};" for i, c in enumerate(DEGRADE))
    return (f"/* {AVERTISSEMENT} */\n/*-- scss:defaults --*/\n{variables}\n{degrade_scss}\n"
            f'$police-texte: "{POLICE}";\n$police-titre: "{POLICE_TITRE}";\n'
            f'$fichier-police-titre: "{POLICE_TITRE.replace(" ", "")}-Titre.woff2";\n')


# Polices web des applications : mêmes fichiers que le site (charte/polices/web/), copiés à côté de chaque application
POLICES_WEB = POLICES / "web"
FICHIER_POLICE_TITRE = f"{POLICE_TITRE.replace(' ', '')}-Titre.woff2"
FACES_TEXTE = [("SourceSans3-Regular.ttf.woff2", "400", "normal"), ("SourceSans3-It.ttf.woff2", "400", "italic"),
               ("SourceSans3-Semibold.ttf.woff2", "600 700", "normal")]
LICENCES_POLICES = ["OFL-SourceSans3.txt", f"OFL-{POLICE_TITRE.replace(' ', '')}.txt"]


def _config_streamlit() -> str:
    """Configuration de l'étude d'impact, à la racine du dépôt : Streamlit Community Cloud lance l'application depuis la
    racine et y lit .streamlit/config.toml. Le texte garde la police Source Sans intégrée à Streamlit (même caractère
    qu'Adobe Source Sans 3, dont le nom, terminé par un chiffre, n'est pas mis entre guillemets par Streamlit) ;
    la police de titre est servie depuis apps/streamlit_impact/static/."""
    faces = [(FICHIER_POLICE_TITRE, POLICE_TITRE, "600 700", "normal")]
    declarations = "".join(f'\n[[theme.fontFaces]]\nfamily = "{famille}"\nurl = "app/static/{fichier}"\nweight = "{poids}"\n'
                           f'style = "{style}"\n' for fichier, famille, poids, style in faces)
    return (f"# {AVERTISSEMENT}\n[theme]\nbase = \"light\"\nprimaryColor = \"{PRUNE}\"\nbackgroundColor = \"{BLANC}\"\n"
            f"secondaryBackgroundColor = \"{FOND}\"\ntextColor = \"{TEXTE}\"\nfont = \"sans-serif\"\n"
            f"headingFont = \"{POLICE_TITRE}\"\n{declarations}\n"
            "[server]\nenableStaticServing = true\n\n[client]\ntoolbarMode = \"minimal\"\n\n[browser]\ngatherUsageStats = false\n")


def _json_applications() -> str:
    contenu = {"avertissement": AVERTISSEMENT, "collectivite": COLLECTIVITE, "couleurs": COULEURS,
               "series": SERIES, "degrade": DEGRADE, "police": POLICE,
               "police_titre": POLICE_TITRE}
    return json.dumps(contenu, ensure_ascii=False, indent=1) + "\n"


def fichiers_derives() -> dict[Path, str]:
    return {
        RACINE / "site" / "couleurs.scss": _scss_site(),
        RACINE / ".streamlit" / "config.toml": _config_streamlit(),
        RACINE / "apps" / "streamlit_impact" / "donnees" / "charte.json": _json_applications(),
        RACINE / "apps" / "shiny_prospective" / "donnees" / "charte.json": _json_applications(),
    }


def polices_applications() -> dict[Path, Path]:
    """Copies des polices web (et de leurs licences) servies par les applications : cible -> source."""
    shiny = [f for f, _, _ in FACES_TEXTE] + [FICHIER_POLICE_TITRE] + LICENCES_POLICES
    streamlit = [FICHIER_POLICE_TITRE, LICENCES_POLICES[1]]
    copies = {RACINE / "apps" / "shiny_prospective" / "www" / "polices" / f: POLICES_WEB / f for f in shiny}
    copies.update({RACINE / "apps" / "streamlit_impact" / "static" / f: POLICES_WEB / f for f in streamlit})
    return copies


def ecrire_derives() -> list[Path]:
    ecrits = []
    for chemin, contenu in fichiers_derives().items():
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_text(contenu, encoding="utf-8")
        ecrits.append(chemin)
    for cible, source in polices_applications().items():
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_bytes(source.read_bytes())
        ecrits.append(cible)
    return ecrits


if __name__ == "__main__":
    for chemin in ecrire_derives():
        print(f"  {chemin.relative_to(RACINE)}")
