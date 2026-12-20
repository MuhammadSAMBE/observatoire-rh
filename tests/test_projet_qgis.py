"""Contrôle de structure du projet QGIS : QGIS n'étant pas exécuté dans les tests, on vérifie le XML produit
(document bien formé, couches et styles attendus, mises en page complètes et reliées à leur carte)."""
import shutil
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

from observatoire.projet_qgis import (FLECHE_NORD, TYPE_CARTE, TYPE_ECHELLE, TYPE_IMAGE, TYPE_LEGENDE, TYPE_PAGE, TYPE_TEXTE,
                                      ecrire_projet)

GPKG = Path(__file__).resolve().parents[1] / "livrables" / "geo" / "diagnostic_territorial.gpkg"


@pytest.fixture(scope="module")
def projet(tmp_path_factory):
    if not GPKG.exists():
        pytest.skip("GeoPackage absent : lancer make territoire")
    dossier = tmp_path_factory.mktemp("qgis")
    gpkg = Path(shutil.copy(GPKG, dossier / GPKG.name))
    qgz = dossier / "diagnostic_territorial.qgz"
    ecrire_projet(gpkg, qgz, {"situation": "situation au 30 septembre 2026", "douze_mois": ""},
                  {"residence": "Sources : test.", "flux": "Sources : test."})
    with zipfile.ZipFile(qgz) as archive:
        return ET.fromstring(archive.read("diagnostic_territorial.qgs"))


def test_couches_et_rendus(projet):
    couches = {c.findtext("datasource").split("layername=")[1]: c for c in projet.iter("maplayer")}
    assert {"sites", "flux_domicile_travail", "communes", "territoires", "departement"} <= set(couches)
    regles = couches["communes"].find("renderer-v2")
    assert regles.get("type") == "RuleRenderer"
    filtres = [r.get("filter") for r in regles.iter("rule")]
    assert '"agents_pour_1000_hab" IS NULL' in filtres and len(filtres) == 5
    secret = regles.find("symbols").findall("symbol")[-1]
    assert [c.get("class") for c in secret.findall("layer")] == ["SimpleFill", "LinePatternFill"]
    for nom in ("sites", "flux_domicile_travail"):
        rendu = couches[nom].find("renderer-v2")
        assert rendu.get("type") == "graduatedSymbol" and len(rendu.findall("ranges/range")) == 4


def test_mises_en_page_completes(projet):
    identifiants = {c.findtext("id") for c in projet.iter("maplayer")}
    mises_en_page = projet.findall("Layouts/Layout")
    assert [m.get("name") for m in mises_en_page] == ["Résidence des agents", "Flux domicile-travail"]
    for mise_en_page in mises_en_page:
        elements = mise_en_page.iter("LayoutItem")
        par_type = {}
        for e in elements:
            par_type.setdefault(int(e.get("type")), []).append(e)
        assert {TYPE_PAGE, TYPE_CARTE, TYPE_IMAGE, TYPE_TEXTE, TYPE_LEGENDE, TYPE_ECHELLE} <= set(par_type)
        carte = par_type[TYPE_CARTE][0]
        uuid = carte.get("uuid")
        assert carte.get("keepLayerSet") == "true"
        assert {c.text for c in carte.iter("Layer")} <= identifiants
        assert par_type[TYPE_LEGENDE][0].get("map_uuid") == uuid
        assert par_type[TYPE_ECHELLE][0].get("mapUuid") == uuid and par_type[TYPE_ECHELLE][0].get("unitType") == "km"
        nord = par_type[TYPE_IMAGE][0]
        assert nord.get("file") == FLECHE_NORD and nord.get("mapUuid") == uuid
        textes = {t.get("id"): t.get("labelText") for t in par_type[TYPE_TEXTE]}
        assert textes["Titre"] and "2026" in textes["Sous-titre"] and textes["Sources"].startswith("Sources")
