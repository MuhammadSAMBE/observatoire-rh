"""Contrôles qualité de l'extraction SIRH avant chargement dans l'infocentre.

Deux niveaux : une anomalie bloquante écarte la ligne des traitements (anti-jointure dans le staging dbt),
un avertissement est signalé au gestionnaire sans exclure la ligne.
"""

from datetime import date

import pandas as pd
import pandera.pandas as pa

from observatoire.config import parametres
from observatoire.simulation import GRILLES

DEBUT = date.fromisoformat(parametres()["periode"]["debut"])
STATUTS = ["Titulaire", "Stagiaire", "Contractuel permanent", "Contractuel non permanent"]

REGLES = {
    "R01": ("agents", "Identifiant agent en double", "bloquante"),
    "R02": ("agents", "Sexe absent ou non conforme", "bloquante"),
    "R03": ("agents", "Âge incohérent (moins de 16 ans ou plus de 70 ans au début de la période)", "bloquante"),
    "R04": ("agents", "Commune de résidence hors référentiel", "avertissement"),
    "R10": ("affectations", "Poste inconnu du référentiel des postes", "bloquante"),
    "R11": ("affectations", "Date de fin antérieure à la date de début", "bloquante"),
    "R12": ("affectations", "Statut ou quotité non conforme", "bloquante"),
    "R13": ("affectations", "Agent inconnu", "bloquante"),
    "R20": ("absences", "Motif d'absence inconnu", "bloquante"),
    "R21": ("absences", "Date de fin antérieure à la date de début", "bloquante"),
    "R22": ("absences", "Ligne d'absence en double", "bloquante"),
    "R23": ("absences", "Absence en dehors des périodes d'affectation", "bloquante"),
    "R24": ("absences", "Absence qui chevauche une autre absence du même agent", "bloquante"),
    "R25": ("absences", "Congé de maternité saisi pour un agent de sexe masculin", "bloquante"),
    "R26": ("absences", "Saisie plus de 30 jours après le début de l'arrêt", "avertissement"),
    "R30": ("remunerations", "Indice majoré hors grille", "bloquante"),
    "R31": ("remunerations", "Montant brut négatif", "bloquante"),
    "R32": ("remunerations", "Agent inconnu", "bloquante"),
}

SCHEMAS = {
    "agents": pa.DataFrameSchema({
        "agent_id": pa.Column(str, nullable=False),
        "sexe": pa.Column(str, pa.Check.isin(["F", "M"]), nullable=True),
        "code_commune_residence": pa.Column(str, pa.Check.str_matches(r"^\d[\dAB]\d{3}$")),
        "nb_enfants_a_charge": pa.Column(int, pa.Check.ge(0)),
        "teletravail_jours_semaine": pa.Column(int, pa.Check.isin([0, 1, 2, 3])),
    }),
    "affectations": pa.DataFrameSchema({
        "affectation_id": pa.Column(str, unique=True),
        "quotite": pa.Column(float, pa.Check.isin([0.5, 0.8, 0.9, 1.0])),
        "statut": pa.Column(str, pa.Check.isin(STATUTS)),
    }),
    "absences": pa.DataFrameSchema({
        "absence_id": pa.Column(str),
        "type_arret": pa.Column(str, pa.Check.isin(["Initial", "Prolongation"])),
    }),
    "remunerations": pa.DataFrameSchema({
        "traitement_indiciaire": pa.Column(float, pa.Check.ge(0)),
        "charges_patronales": pa.Column(float),
    }),
}


def _anomalies(table: pd.DataFrame, masque: pd.Series, regle: str, detail: pd.Series | str = "") -> pd.DataFrame:
    lignes = table.loc[masque]
    if isinstance(detail, pd.Series):
        detail = detail.loc[masque].astype(str)
    return pd.DataFrame({"table_source": REGLES[regle][0], "ligne": lignes["ligne"].to_numpy(),
                         "cle": lignes.iloc[:, 1].astype(str).to_numpy(), "regle": regle,
                         "libelle": REGLES[regle][1], "gravite": REGLES[regle][2], "detail": detail})


def _structure(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    # Contrôle de structure : les cas en échec sont rapportés comme anomalies de type « S »
    resultats = []
    for nom, schema in SCHEMAS.items():
        try:
            schema.validate(tables[nom], lazy=True)
        except pa.errors.SchemaErrors as erreurs:
            cas = erreurs.failure_cases.dropna(subset=["index"])
            cas = cas[cas["check"].astype(str) != "isin(['F', 'M'])"]
            for _, c in cas.iterrows():
                resultats.append({"table_source": nom, "ligne": int(tables[nom].loc[int(c["index"]), "ligne"]),
                                  "cle": "", "regle": "S00", "libelle": f"Structure : {c['column']} {c['check']}",
                                  "gravite": "bloquante", "detail": str(c["failure_case"])})
    return pd.DataFrame(resultats)


def controler(tables: dict[str, pd.DataFrame], communes: set[str]) -> pd.DataFrame:
    ag, af, ab, re, po = (tables[n] for n in ("agents", "affectations", "absences", "remunerations", "postes"))
    motifs = set(tables["motifs_absence"]["code_motif"])
    res = [_structure(tables)]

    naissance = pd.to_datetime(ag.mois_naissance, errors="coerce")
    age = (pd.Timestamp(DEBUT) - naissance).dt.days / 365.25
    res += [
        _anomalies(ag, ag.duplicated("agent_id", keep="first"), "R01"),
        _anomalies(ag, ~ag.sexe.isin(["F", "M"]), "R02", ag.sexe),
        _anomalies(ag, (age < 16) | (age > 70) | age.isna(), "R03", naissance.dt.date),
        _anomalies(ag, ~ag.code_commune_residence.isin(communes), "R04", ag.code_commune_residence),
    ]
    agents_connus = set(ag.agent_id)
    res += [
        _anomalies(af, ~af.poste_id.isin(po.poste_id), "R10", af.poste_id),
        _anomalies(af, af.date_fin.notna() & (af.date_fin < af.date_debut), "R11", af.date_debut.astype(str) + " > " + af.date_fin.astype(str)),
        _anomalies(af, ~af.statut.isin(STATUTS) | ~af.quotite.isin([0.5, 0.8, 0.9, 1.0]), "R12", af.statut),
        _anomalies(af, ~af.agent_id.isin(agents_connus), "R13"),
    ]

    res += [
        _anomalies(ab, ~ab.code_motif.isin(motifs), "R20", ab.code_motif),
        _anomalies(ab, ab.date_fin < ab.date_debut, "R21", ab.date_debut.astype(str) + " > " + ab.date_fin.astype(str)),
        _anomalies(ab, ab.duplicated(["absence_id", "agent_id", "date_debut", "date_fin", "code_motif"], keep="first"), "R22", ab.absence_id),
    ]
    af_valides = af[(af.date_fin.isna() | (af.date_fin >= af.date_debut))]
    bornes = af_valides.groupby("agent_id").agg(entree=("date_debut", "min"), sortie=("date_fin", lambda s: None if s.isna().any() else s.max()))
    b = ab.join(bornes, on="agent_id")
    hors = (b.date_debut < b.entree) | (b.sortie.notna() & (b.date_debut > b.sortie))
    res.append(_anomalies(ab, hors.fillna(True), "R23", b.entree.astype(str)))

    propres = ab[~ab.duplicated(["absence_id", "agent_id", "date_debut", "date_fin", "code_motif"], keep="first")
                 & (ab.date_fin >= ab.date_debut)].sort_values(["agent_id", "date_debut", "absence_id"])
    fin_precedente = propres.groupby("agent_id").date_fin.shift()
    chevauche = propres.index[propres.date_debut <= fin_precedente]
    res.append(_anomalies(ab, ab.index.isin(chevauche), "R24", ab.absence_id))
    sexe = ab.agent_id.map(ag.drop_duplicates("agent_id").set_index("agent_id").sexe)
    res.append(_anomalies(ab, (ab.code_motif == "MAT") & (sexe == "M"), "R25"))
    delai = (pd.to_datetime(ab.date_saisie) - pd.to_datetime(ab.date_debut)).dt.days
    res.append(_anomalies(ab, delai > 30, "R26", delai.astype(str) + " jours"))

    im_max = max(g[2] for g in GRILLES.values())
    res += [
        _anomalies(re, (re.indice_majore > im_max) | (re.indice_majore < 300), "R30", re.indice_majore),
        _anomalies(re, re.brut_total < 0, "R31", re.brut_total),
        _anomalies(re, ~re.agent_id.isin(agents_connus), "R32"),
    ]
    anomalies = pd.concat([r for r in res if len(r)], ignore_index=True)
    anomalies["date_controle"] = pd.Timestamp.today().date()
    return anomalies


def synthese(anomalies: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    lignes = []
    for regle, (table, libelle, gravite) in REGLES.items():
        n = int((anomalies.regle == regle).sum())
        lignes.append({"regle": regle, "table_source": table, "libelle": libelle, "gravite": gravite,
                       "lignes_controlees": len(tables[table]), "anomalies": n,
                       "taux_pour_mille": round(1000 * n / max(len(tables[table]), 1), 2)})
    structure = anomalies[anomalies.regle == "S00"]
    if len(structure):
        lignes.append({"regle": "S00", "table_source": "toutes", "libelle": "Contrôles de structure (pandera)",
                       "gravite": "bloquante", "lignes_controlees": None, "anomalies": len(structure), "taux_pour_mille": None})
    return pd.DataFrame(lignes)
