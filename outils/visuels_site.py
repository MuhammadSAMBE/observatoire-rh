"""Visuels du portfolio : image d'ouverture, figures des pages et versions allégées (WebP) des cartes et captures.

Lit le GeoPackage du diagnostic territorial, les fichiers agrégés de l'étude d'impact, les cartes, les captures, un
bilan Excel et le rapport de qualité ; n'interroge pas la base. Les fichiers produits vont dans livrables/site/, que
site/preparer.py copie dans le site.

Usage (LibreOffice pour l'extrait du bilan) :
    uv run --with pymupdf python outils/visuels_site.py
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image

from observatoire.charte import (BLANC, GRIS, GRIS_CLAIR, GRIS_FONCE, PRUNE, TEXTE, VERT_EAU, appliquer_style, nombre)
from observatoire.config import LIVRABLES, RACINE
from observatoire.notes_bilans import figure_directions
from observatoire.territoire import LIMITE_TERRITOIRE, largeur_flux

IMPACT = RACINE / "apps" / "streamlit_impact"
sys.path.insert(0, str(IMPACT))
from scenario import Parametres, detail, effets  # noqa: E402

SORTIE = LIVRABLES / "site"
GPKG = LIVRABLES / "geo" / "diagnostic_territorial.gpkg"
CAPTURES = LIVRABLES / "captures"
CARTES = LIVRABLES / "cartes"
FIGURES = LIVRABLES / "notes" / "figures"
QUALITE_WEBP = 82
# recadrages des captures Metabase (fractions de la largeur et de la hauteur : gauche, haut, droite, bas)
METABASE = {
    "indicateurs": (0.208, 0.2025, 0.793, 0.2815),   # taux d'absentéisme, maladie ordinaire, coût, et leurs écarts
    "directions": (0.208, 0.4555, 0.501, 0.6032),    # taux par direction : titre et huit premières directions
    "directions_axe": (0.208, 0.7154, 0.501, 0.741), # axe des taux et légende du même graphique
    "territoires": (0.501, 0.741, 0.793, 0.884),     # agents par territoire de résidence
    "routes": (0.207, 0.588, 0.793, 0.818),          # direction des routes : mêmes indicateurs, décembre 2025
}
# documents montrés en vignette (première page) sur la page des réalisations
DOCUMENTS = ["notes/synthese_direction", "cadrage/note_cadrage", "cadrage/fiche_demande_etude", "notes/veille_absenteisme",
             "notes/note_diagnostic_organisationnel", "notes/note_rgpd", "notes/guide_passation",
             "notes/note_bilan_absenteisme_2025", "notes/note_bilan_absenteisme_T3_2026"]


def webp(image: Image.Image, nom: str, largeur: int | None = None) -> Path:
    """Enregistre en WebP, redimensionné à `largeur` pixels au plus."""
    if largeur and image.width > largeur:
        image = image.resize((largeur, round(image.height * largeur / image.width)), Image.LANCZOS)
    chemin = SORTIE / f"{nom}.webp"
    image.save(chemin, "WEBP", quality=QUALITE_WEBP, method=6)
    return chemin


def recadrer(source: Path, nom: str, boite: tuple[float, float, float, float] | None = None, largeur: int = 1600) -> Path:
    """Recadre une image (boîte en fractions de la largeur et de la hauteur : gauche, haut, droite, bas)."""
    image = Image.open(source).convert("RGB")
    if boite:
        g, h, d, b = boite
        image = image.crop((round(g * image.width), round(h * image.height), round(d * image.width), round(b * image.height)))
    return webp(image, nom, largeur)


def empiler(source: Path, nom: str, boites: list[tuple[float, float, float, float]], largeur: int) -> Path:
    """Recadre plusieurs zones d'une image et les empile de haut en bas."""
    image = Image.open(source).convert("RGB")
    zones = [image.crop((round(g * image.width), round(h * image.height), round(d * image.width), round(b * image.height)))
             for g, h, d, b in boites]
    pile = Image.new("RGB", (max(z.width for z in zones), sum(z.height for z in zones)), "white")
    y = 0
    for zone in zones:
        pile.paste(zone, (0, y))
        y += zone.height
    return webp(pile, nom, largeur)


def juxtaposer(image: Image.Image, colonnes: list[tuple[float, float]], haut: float = 0.0) -> Image.Image:
    """Garde quelques bandes verticales d'une image (fractions de la largeur) et les met côte à côte."""
    y = round(haut * image.height)
    bandes = [image.crop((round(g * image.width), y, round(d * image.width), image.height)) for g, d in colonnes]
    rangee = Image.new("RGB", (sum(b.width for b in bandes), bandes[0].height), "white")
    x = 0
    for bande in bandes:
        rangee.paste(bande, (x, 0))
        x += bande.width
    return rangee


def tiers(boite: tuple[float, float, float, float]) -> list[tuple[float, float, float, float]]:
    """Découpe une rangée de trois tuiles Metabase en trois colonnes, à empiler sur les petits écrans."""
    g, h, d, b = boite
    pas = (d - g) / 3
    return [(g + i * pas, h, g + (i + 1) * pas, b) for i in range(3)]


def departs_etroit() -> Path:
    """Départs par année en barres horizontales, pour les petits écrans."""
    from observatoire import prospective
    from observatoire.notes_synthese import figure_departs

    with tempfile.TemporaryDirectory() as dossier:
        png = Path(dossier) / "departs.png"
        figure_departs(prospective.synthese(), png, etroit=True)
        return webp(Image.open(png).convert("RGB"), "synthese_departs_etroit", 800)


def directions_metabase_etroit(source: Path) -> Path:
    """Graphique Metabase des directions pour les petits écrans : chaque libellé passe au-dessus de ses deux barres."""
    import numpy as np

    image = Image.open(source).convert("RGB")
    g, h, d, _ = METABASE["directions"]
    _, h_axe, _, b_axe = METABASE["directions_axe"]
    zone = lambda haut, bas: image.crop((round(g * image.width), round(haut * image.height),
                                         round(d * image.width), round(bas * image.height)))
    barres, axe = zone(h, METABASE["directions"][3]), zone(h_axe, b_axe)
    pixels = np.array(barres)
    prune = (pixels[:, :, 0] > 130) & (pixels[:, :, 1] < 80) & (pixels[:, :, 2] > 60)
    lignes = np.where(prune[:, 520:].any(1))[0]
    gauche, droite, zero = 500, 1000, 31          # zone des barres, position de l'axe zéro dans la nouvelle image
    morceaux = []
    for groupe in np.split(lignes, np.where(np.diff(lignes) > 1)[0] + 1):
        haut, epaisseur = groupe[0], groupe[-1] - groupe[0]
        libelle = barres.crop((10, haut + epaisseur - 22, 515, haut + epaisseur + 22))
        encre = np.array(libelle.convert("L")) < 150
        xs, ys = np.where(encre.any(0))[0], np.where(encre.any(1))[0]
        libelle = libelle.crop((xs[0], max(ys[0] - 4, 0), xs[-1] + 2, min(ys[-1] + 6, libelle.height)))
        morceaux += [(libelle, zero, 10), (barres.crop((gauche + 20, haut - 8, droite, haut + 2 * epaisseur + 11)), 20, 0)]
    morceaux.append((axe.crop((gauche, 0, droite, axe.height)), 0, 0))
    pile = Image.new("RGB", (droite - gauche, sum(m.height + avant for m, _, avant in morceaux)), "white")
    y = 0
    for morceau, x, avant in morceaux:
        y += avant
        pile.paste(morceau, (x, y))
        y += morceau.height
    return webp(pile, "metabase_directions_etroit", 700)


def directions_etroit() -> Path:
    """Version en hauteur du graphique des directions du bilan 2025, pour les petits écrans."""
    resume = json.loads((LIVRABLES / "bilans" / "bilan_absenteisme_2025.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as dossier:
        png = Path(dossier) / "directions.png"
        figure_directions(resume, png, etroit=True)
        return webp(Image.open(png).convert("RGB"), "note_bilan_absenteisme_2025_directions_etroit", 800)


def ouverture() -> Path:
    """Carte des flux domicile-travail sans habillage, sur fond transparent, pour l'ouverture de l'accueil."""
    couche = lambda nom: gpd.read_file(GPKG, layer=nom)  # noqa: E731
    dep, terr, sites, flux = couche("departement"), couche("territoires"), couche("sites"), couche("flux_domicile_travail")
    fig = plt.figure(figsize=(12, 7.2))
    ax = fig.add_axes((0, 0, 1, 1))
    terr.plot(ax=ax, color=BLANC, edgecolor="none")
    interieures = gpd.GeoSeries([terr.boundary.union_all().difference(dep.boundary.union_all().buffer(80))], crs=terr.crs)
    interieures.plot(ax=ax, color=GRIS_CLAIR, lw=LIMITE_TERRITOIRE["lw"])
    dep.boundary.plot(ax=ax, color=GRIS, lw=0.9)
    f = flux.sort_values("agents")
    f.plot(ax=ax, color=PRUNE, linewidth=1.3 * largeur_flux(f.agents.astype(float)), alpha=0.62, capstyle="round")
    sites.plot(ax=ax, color=VERT_EAU, markersize=26, edgecolor=TEXTE, lw=0.6, zorder=5)
    ax.set_axis_off()
    xmin, ymin, xmax, ymax = dep.total_bounds
    marge = 0.02 * (xmax - xmin)
    ax.set_xlim(xmin - marge, xmax + marge)
    ax.set_ylim(ymin - marge, ymax + marge)
    ax.set_aspect("equal")
    with tempfile.TemporaryDirectory() as dossier:
        png = Path(dossier) / "ouverture.png"
        fig.savefig(png, transparent=True, dpi=170, bbox_inches="tight", pad_inches=0)
        plt.close(fig)
        return webp(Image.open(png), "ouverture_flux", 2000)


def scenarios() -> pd.DataFrame:
    """Regroupement des deux maisons des solidarités de Montpellier sur chacun des quatre sites candidats."""
    lire = lambda nom: pd.read_csv(IMPACT / "donnees" / nom, dtype={"code_commune": str})  # noqa: E731
    flux, trajets, sites = lire("flux_domicile_travail.csv"), lire("temps_trajet.csv"), lire("sites.csv")
    lignes = []
    for accueil in sites[sites.type_site == "candidat"].code_site:
        c = detail(flux, trajets, ["S02", "S03"], accueil)
        sans, avec = effets(c, Parametres()), effets(c, Parametres(jours_tt=1))
        nom = sites.set_index("code_site").nom_site[accueil].replace("Site candidat ", "")
        lignes.append({"site": nom, **sans, "km_avec_tt": avec["km_apres"]})
    return pd.DataFrame(lignes).sort_values("trajet_apres")


def figure_candidats(s: pd.DataFrame, etroit: bool = False) -> Path:
    """Trajet moyen après regroupement, par site candidat, comparé au trajet actuel.
    Version étroite pour les téléphones : nom du site au-dessus de sa barre, sans annotation."""
    appliquer_style()
    fig, ax = plt.subplots(figsize=(3.7, 3.6) if etroit else (10, 3.3))
    meilleur = s.trajet_apres.idxmin()
    couleurs = [PRUNE if i == meilleur else GRIS_CLAIR for i in s.index]
    pas = 1.45 if etroit else 1
    y = [pas * i for i in range(len(s))][::-1]
    ax.barh(y, s.trajet_apres, color=couleurs, height=0.62)
    actuel = s.trajet_avant.iloc[0]
    if etroit:  # trait à hauteur des barres seulement, pour ne pas barrer les noms des sites
        ax.vlines([actuel] * len(y), [yi - 0.42 for yi in y], [yi + 0.42 for yi in y], color=TEXTE, lw=1, ls=(0, (3, 2)))
    else:
        ax.axvline(actuel, color=TEXTE, lw=1, ls=(0, (3, 2)))
    ax.text(actuel + 0.5, y[0] + (1.0 if etroit else 0.55), f"aujourd'hui : {nombre(actuel, 1)} min", ha="left",
            va="bottom", fontsize=9, color=TEXTE)
    for yi, (_, r) in zip(y, s.iterrows()):
        ax.text(r.trajet_apres + 0.6, yi, f"{nombre(r.trajet_apres, 1)} min", va="center", fontsize=9.5, color=TEXTE)
        if etroit:
            ax.text(0, yi + 0.36, r.site, va="bottom", fontsize=9.5, color=TEXTE)
        elif r.allonges_15:
            ax.text(r.trajet_apres + 8.5, yi, f"{nombre(r.allonges_15)} agents sur {nombre(r.agents)} à plus de 15 min de plus",
                    va="center", fontsize=9, color=GRIS_FONCE)
    if etroit:
        ax.set_yticks([])
        ax.set_xlim(0, 50)
        ax.set_ylim(-0.5, y[0] + 1.3)
        ax.set_xlabel("Trajet aller moyen (minutes)", color=GRIS_FONCE)
    else:
        ax.set_yticks(y, s.site, fontsize=10)
        ax.set_xlim(0, 80)
        ax.set_xlabel("Trajet aller moyen après regroupement (minutes)", color=GRIS_FONCE)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRIS_CLAIR, lw=0.6)
    ax.spines["left"].set_visible(False)
    chemin = SORTIE / f"impact_candidats{'_etroit' if etroit else ''}.svg"
    fig.savefig(chemin, format="svg", bbox_inches="tight", pad_inches=0.05, transparent=True)
    plt.close(fig)
    return chemin


def ecart(x: float) -> str:
    """Écart relatif signé, au format français (signe moins typographique)."""
    texte = nombre(abs(100 * x), 1) + "\u202f%"
    return ("+" if x >= 0 else "\u2212") + texte


def tableau_kilometres(s: pd.DataFrame) -> Path:
    """Variation des kilomètres parcourus en un an selon le site d'accueil, avec et sans télétravail supplémentaire."""
    meilleur = s.trajet_apres.idxmin()
    lignes = "\n".join(
        f'<tr{" class=\"retenu\"" if i == meilleur else ""}><td>{r.site}</td>'
        f"<td>{ecart(r.km_apres / r.km_avant - 1)}</td><td>{ecart(r.km_avec_tt / r.km_avant - 1)}</td></tr>"
        for i, r in s.iterrows())
    html = f"""<!-- Fichier produit par outils/visuels_site.py : ne pas modifier. -->
<table class="table">
<thead><tr><th>Site d'accueil</th><th>Kilomètres sans télétravail de plus</th>
<th>Avec un jour de télétravail de plus</th></tr></thead>
<tbody>
{lignes}
</tbody>
</table>
"""
    chemin = SORTIE / "impact_kilometres.html"
    chemin.write_text(html, encoding="utf-8")
    return chemin


def extrait_bilan() -> Path:
    """Premier onglet du bilan annuel 2025, rendu par LibreOffice."""
    import pymupdf

    with tempfile.TemporaryDirectory() as dossier:
        subprocess.run(["soffice", f"-env:UserInstallation=file://{dossier}/profil", "--headless", "--convert-to", "pdf",
                        "--outdir", dossier, str(LIVRABLES / "bilans" / "bilan_absenteisme_2025.xlsx")],
                       check=True, capture_output=True)
        page = pymupdf.open(Path(dossier) / "bilan_absenteisme_2025.pdf")[0]
        # titre du bilan et cinq premières lignes du tableau 1 (coordonnées en points de la page A4 paysage)
        pixels = page.get_pixmap(dpi=240, clip=pymupdf.Rect(58, 70, 616, 241))
        image = Image.frombytes("RGB", (pixels.width, pixels.height), pixels.samples)
    # petits écrans : sans le titre, colonnes Indicateur, 2025 et Écart rapprochées
    etroit = juxtaposer(image, [(0.0, 0.365), (0.645, 0.7125), (0.915, 1.0)], haut=0.39)
    webp(etroit, "extrait_bilan_2025_etroit", 900)
    return webp(image, "extrait_bilan_2025", 1600)


def extrait_rapport_qualite(lignes: int = 5, fenetre: int = 900, nom: str = "extrait_rapport_qualite",
                            masquer: tuple[int, ...] = ()) -> Path:
    """Titre du tableau 1 du rapport de qualité, son en-tête et ses premières lignes (fenêtre étroite : petits écrans)."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p, tempfile.TemporaryDirectory() as dossier:
        navigateur = p.chromium.launch()
        page = navigateur.new_page(viewport={"width": fenetre, "height": 1600}, device_scale_factor=2)
        page.goto((LIVRABLES / "qualite" / "rapport_qualite.html").as_uri())
        # colonnes masquées (numéros à partir de 1) pour la version des petits écrans
        for n in masquer:
            page.add_style_tag(content=f"table:first-of-type tr > :nth-child({n}) {{ display: none; }}")
        haut = page.locator("p.titre-tableau").first.bounding_box()
        bas = page.locator("table").first.locator("tbody tr").nth(lignes - 1).bounding_box()
        tableau = page.locator("table").first.bounding_box()
        png = Path(dossier) / "qualite.png"
        page.screenshot(path=str(png), clip={"x": tableau["x"] - 12, "y": haut["y"] - 12, "width": tableau["width"] + 24,
                                              "height": bas["y"] + bas["height"] - haut["y"] + 14})
        navigateur.close()
        return webp(Image.open(png).convert("RGB"), nom, 1600)


def vignettes_documents() -> list[Path]:
    """Première page de chaque document PDF, en vignette."""
    import pymupdf

    produits = []
    for relatif in DOCUMENTS:
        page = pymupdf.open(LIVRABLES / f"{relatif}.pdf")[0]
        pixels = page.get_pixmap(dpi=110)
        image = Image.frombytes("RGB", (pixels.width, pixels.height), pixels.samples)
        produits.append(webp(image, f"document_{Path(relatif).name}", 640))
    return produits


def produire() -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    s = scenarios()
    produits = [ouverture(), figure_candidats(s), figure_candidats(s, etroit=True), tableau_kilometres(s), extrait_bilan(),
                extrait_rapport_qualite(), extrait_rapport_qualite(4, 560, "extrait_rapport_qualite_etroit", masquer=(2, 5, 7))]
    # cartes : versions allégées pour la galerie
    for nom in ("carte_flux_domicile_travail", "carte_residence_agents", "carte_absenteisme_sites"):
        produits.append(recadrer(CARTES / f"{nom}.png", nom, largeur=1800))
    produits.append(recadrer(CAPTURES / "carte_interactive.png", "carte_interactive", largeur=1600))
    # captures des applications, un élément par image (outils/capturer_applications.py)
    for nom in ("streamlit_carte_castelnau", "streamlit_carte_saint_jean", "streamlit_tableau", "shiny_departs", "shiny_departs_etroit",
                "streamlit_carte_castelnau_etroit", "streamlit_carte_saint_jean_etroit", "shiny_pyramide_10_ans_etroit",
                "shiny_pyramide_10_ans"):
        produits.append(recadrer(CAPTURES / f"{nom}.png", nom, largeur=1400))
    # aperçu de la carte de résidence pour l'accueil, sans le titre ni les sources de la carte
    produits.append(recadrer(CARTES / "carte_residence_agents.png", "apercu_residence", (0.0, 0.125, 1.0, 0.9), 1600))
    # figures des notes (sans titre intégré : le titre est donné par la page)
    for nom in ("note_bilan_absenteisme_2025_directions", "synthese_departs"):
        produits.append(recadrer(FIGURES / f"{nom}.png", nom, largeur=1440))
    produits.append(directions_etroit())
    # tableau de bord Metabase : un élément par image (trois indicateurs, un graphique, une carte)
    complet = CAPTURES / "metabase_tableau_de_bord.png"
    produits.append(recadrer(complet, "metabase_indicateurs", METABASE["indicateurs"], 1400))
    produits.append(empiler(complet, "metabase_directions", [METABASE["directions"], METABASE["directions_axe"]], 1000))
    produits.append(recadrer(complet, "metabase_territoires", METABASE["territoires"], 1000))
    produits.append(recadrer(CAPTURES / "metabase_filtre_direction.png", "metabase_routes", METABASE["routes"], 1400))
    produits.append(empiler(complet, "metabase_indicateurs_etroit", tiers(METABASE["indicateurs"]), 700))
    produits.append(empiler(CAPTURES / "metabase_filtre_direction.png", "metabase_routes_etroit", tiers(METABASE["routes"]), 700))
    produits.append(departs_etroit())
    produits.append(directions_metabase_etroit(complet))
    produits.extend(vignettes_documents())
    for chemin in produits:
        print(f"{chemin.relative_to(RACINE)}  {chemin.stat().st_size / 1024:.0f} Ko")
    print(s[["site", "trajet_avant", "trajet_apres", "allonges_15", "km_avant", "km_apres", "km_avec_tt"]].round(1).to_string())


if __name__ == "__main__":
    produire()
