from datetime import date

import pandas as pd
import pytest

from observatoire.base import lire
from observatoire.charte import nombre, pourcent
from observatoire.confidentialite import SEUIL
from observatoire.indicateurs import Periode, indicateurs

INJECTEES = ["R01", "R02", "R03", "R10", "R11", "R20", "R21", "R22", "R24", "R25", "R30", "R31"]


def test_periodes():
    t = Periode.trimestre("2026T3")
    assert (t.debut, t.fin, t.jours) == (date(2026, 7, 1), date(2026, 9, 30), 92)
    assert t.precedente().libelle == "T3 2025"
    assert Periode.annee(2024).jours == 366


def test_format_francais():
    assert nombre(1234567.891, 1) == "1\u202f234\u202f567,9"
    assert pourcent(0.0823) == "8,2\u00a0%"


def test_toutes_les_anomalies_injectees_sont_detectees(base):
    trouvees = set(lire("select distinct regle from qualite.anomalies").regle)
    assert set(INJECTEES) <= trouvees


def test_lignes_bloquantes_absentes_du_staging(base):
    c = lire("""
        select (select count(*) from brut.absences) as brut,
               (select count(distinct ligne) from qualite.anomalies
                 where table_source = 'absences' and gravite = 'bloquante') as bloquantes,
               (select count(*) from staging.stg_absences) as staging,
               (select count(*) from staging.stg_absences where date_fin < date_debut
                   or code_motif not in (select code_motif from staging.stg_motifs_absence)) as incoherentes""").iloc[0]
    assert c.staging <= c.brut - c.bloquantes
    assert c.incoherentes == 0


def test_taux_global_egal_a_la_somme_des_categories(base):
    p = Periode.annee(2025)
    ensemble = indicateurs(p).iloc[0]
    cat = indicateurs(p, "categorie")
    taux_recompose = (cat.taux_absenteisme * cat.effectif_moyen).sum() / cat.effectif_moyen.sum()
    assert taux_recompose == pytest.approx(ensemble.taux_absenteisme, rel=1e-9)
    assert 0 < ensemble.taux_absenteisme < 0.2


def test_vues_de_diffusion_sans_cellule_sous_le_seuil(base):
    for vue, colonne in [("diff_absenteisme_annuel_direction", "effectif_moyen"), ("diff_sites", "effectif"),
                         ("diff_residence_communes", "agents_residents")]:
        t = lire(f"select {colonne} from diffusion.{vue}")
        valeurs = pd.to_numeric(t[colonne], errors="coerce").dropna()
        assert (valeurs >= SEUIL).all(), vue
