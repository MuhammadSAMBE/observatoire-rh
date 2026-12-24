"""Les graphiques et cartes de l'accueil sont à jour, et les chiffres écrits dans site/index.qmd sont ceux des données."""

import json
import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "outils"))
import visuels_site as visuels  # noqa: E402

FINE, INSECABLE = "\u202f", "\u00a0"


@pytest.fixture(scope="module")
def fragments():
    return visuels.fragments_accueil()


@pytest.fixture(scope="module")
def accueil():
    # texte de la page, espaces fines et insécables ramenées à des espaces ordinaires
    return re.sub(f"[{FINE}{INSECABLE}]", " ", (RACINE / "site" / "index.qmd").read_text(encoding="utf-8"))


NOMBRE = re.compile(r"-?\d+(?:\.\d+)?")


def squelette(contenu: str) -> tuple[str, list[float]]:
    """Texte sans les tracés des contours, nombres à part : la simplification des contours et les arrondis au dixième
    peuvent différer d'un processeur à l'autre (Mac et serveur Linux de l'intégration continue)."""
    sans_traces = re.sub(r'<path([^>]*?) d="[^"]*"', r"<path\1", contenu)
    return NOMBRE.sub("#", sans_traces), [float(n) for n in NOMBRE.findall(sans_traces)]


def test_fragments_a_jour(fragments):
    for nom, contenu in fragments.items():
        chemin = visuels.ACCUEIL / f"{nom}.html"
        assert chemin.exists(), f"{chemin.name} absent : lancer uv run python outils/visuels_site.py accueil"
        attendu, nombres_attendus = squelette(contenu)
        lu, nombres_lus = squelette(chemin.read_text(encoding="utf-8"))
        perime = f"{chemin.name} périmé : lancer uv run python outils/visuels_site.py accueil"
        if lu != attendu:
            debut = next(i for i, (a, b) in enumerate(zip(lu + "\0", attendu + "\0")) if a != b)
            pytest.fail(f"{perime} (écart vers « {lu[max(debut - 60, 0):debut + 60]} » / « {attendu[max(debut - 60, 0):debut + 60]} »)")
        ecarts = [abs(a - b) for a, b in zip(nombres_lus, nombres_attendus)]
        assert len(nombres_lus) == len(nombres_attendus) and max(ecarts, default=0) <= 0.15, f"{perime} (écart maximal {max(ecarts):.3f})"


def test_fragments_inclus(accueil, fragments):
    for nom in fragments:
        assert f"{{{{< include ../livrables/site/accueil/{nom}.html >}}}}" in accueil


def test_chiffres_de_l_accueil(accueil):
    from observatoire import prospective

    synthese = prospective.synthese()
    assert f"{visuels.fr(synthese['effectif'], 0).replace(FINE, ' ')} agents" in accueil
    assert f"Environ {round(synthese['departs_5_ans'], -1):.0f} départs en retraite d’ici 2031" in accueil
    s = visuels.scenarios()
    assert f"{s.agents.iloc[0]} agents à regrouper" in accueil
    assert s.iloc[0].site + ", le site qui allonge le moins les trajets" in accueil
    bilan = json.loads((visuels.LIVRABLES / "bilans" / "bilan_absenteisme_2025.json").read_text(encoding="utf-8"))
    baisse = 100 * (bilan["indicateurs_comparaison"]["taux_absenteisme"] - bilan["indicateurs"]["taux_absenteisme"])
    assert f"baisse de {visuels.fr(baisse)} point en 2025" in accueil


def test_anomalies(accueil, fragments):
    ecartees, signalees = (int(n) for n in re.findall(r"</i>(\d+) (?:écartées|signalées)", fragments["anomalies"]))
    assert f"{ecartees + signalees} anomalies repérées" in accueil
    assert fragments["anomalies"].count("<circle") == ecartees + signalees


def test_cartes(fragments):
    # 86 sites et un trait par flux de 5 agents ou plus, dans le repère de 1000 unités
    assert fragments["carte_flux"].count("<circle") == 86
    assert 'viewBox="-6 -6 1012 648"' in fragments["carte_flux"] and 'viewBox="-6 -6 1012 648"' in fragments["carte_residence"]
    assert sum(fragments["carte_residence"].count(f'<g class="c{c}">') for c in range(4)) == 4
