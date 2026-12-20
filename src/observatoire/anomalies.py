"""Dégradation volontaire de l'extraction simulée, pour reproduire les défauts courants d'un SIRH."""

from datetime import date, timedelta

import numpy as np
import pandas as pd

ANOMALIES_INJECTEES = {
    "agents": {"doublon": 3, "sexe_manquant": 4, "naissance_aberrante": 5},
    "affectations": {"poste_inconnu": 4, "dates_inversees": 3},
    "absences": {"doublon": 40, "dates_inversees": 15, "motif_inconnu": 12, "hors_affectation": 10,
                 "chevauchement": 8, "maternite_homme": 3},
    "remunerations": {"indice_aberrant": 10, "brut_negatif": 5},
}


def injecter(tables: dict[str, pd.DataFrame], graine: int = 3434) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(graine)
    t = {nom: table.copy() for nom, table in tables.items()}
    n = ANOMALIES_INJECTEES

    def tirer(table: pd.DataFrame, k: int, filtre=None) -> pd.Index:
        candidats = table.index if filtre is None else table.index[filtre]
        return pd.Index(rng.choice(candidats, size=k, replace=False))

    ag = t["agents"]
    ag.loc[tirer(ag, n["agents"]["sexe_manquant"]), "sexe"] = None
    ag.loc[tirer(ag, n["agents"]["naissance_aberrante"]), "date_naissance"] = date(1900, 1, 1)
    t["agents"] = pd.concat([ag, ag.loc[tirer(ag, n["agents"]["doublon"])]], ignore_index=True)

    af = t["affectations"]
    af.loc[tirer(af, n["affectations"]["poste_inconnu"]), "poste_id"] = "P99999"
    idx = tirer(af, n["affectations"]["dates_inversees"], af.date_fin.notna())
    af.loc[idx, ["date_debut", "date_fin"]] = af.loc[idx, ["date_fin", "date_debut"]].to_numpy()

    ab = t["absences"]
    idx = tirer(ab, n["absences"]["dates_inversees"], (ab.date_fin - ab.date_debut).apply(lambda d: d.days) > 2)
    ab.loc[idx, ["date_debut", "date_fin"]] = ab.loc[idx, ["date_fin", "date_debut"]].to_numpy()
    ab.loc[tirer(ab, n["absences"]["motif_inconnu"]), "code_motif"] = "MAL"
    entree = af.groupby("matricule").date_debut.min()
    idx = tirer(ab, n["absences"]["hors_affectation"], ab.matricule.map(entree) > date(2024, 1, 1))
    ab.loc[idx, "date_debut"] = ab.loc[idx, "matricule"].map(entree) - timedelta(days=200)
    ab.loc[idx, "date_fin"] = ab.loc[idx, "date_debut"] + timedelta(days=4)
    hommes = t["agents"].loc[t["agents"].sexe == "M", "matricule"]
    idx = tirer(ab, n["absences"]["maternite_homme"], ab.matricule.isin(hommes) & (ab.code_motif == "MO"))
    ab.loc[idx, "code_motif"] = "MAT"
    chevauchements = ab.loc[tirer(ab, n["absences"]["chevauchement"], (ab.code_motif == "MO") & (ab.type_arret == "Initial"))].copy()
    chevauchements["date_debut"] = chevauchements["date_debut"] + timedelta(days=1)
    chevauchements["absence_id"] = chevauchements["absence_id"] + "-bis"
    doublons = ab.loc[tirer(ab, n["absences"]["doublon"])]
    t["absences"] = pd.concat([ab, chevauchements, doublons], ignore_index=True)

    re = t["remunerations"]
    re.loc[tirer(re, n["remunerations"]["indice_aberrant"]), "indice_majore"] = 9999
    re.loc[tirer(re, n["remunerations"]["brut_negatif"]), "brut_total"] = -1250.0

    # numéro de ligne de l'extraction : clé technique utilisée par les contrôles qualité
    for nom in t:
        t[nom] = t[nom].reset_index(drop=True)
        t[nom].insert(0, "ligne", np.arange(1, len(t[nom]) + 1))
    return t
