"""Indicateurs normalisés d'absentéisme, calculés depuis les marts de l'infocentre.

Périmètre : agents sur emploi permanent (titulaires, stagiaires, contractuels permanents).
Toutes les définitions sont reprises dans docs/indicateurs.md.
"""

from dataclasses import dataclass
from datetime import date

import pandas as pd

from observatoire.base import lire

HEURES_ANNUELLES = 1607

AXES = {
    "categorie": ("a.categorie", "Catégorie"),
    "filiere": ("a.filiere", "Filière"),
    "direction": ("d.nom_direction", "Direction"),
    "dga": ("a.dga", "DGA"),
    "tranche_age": ("a.tranche_age", "Tranche d'âge"),
    "sexe": ("case a.sexe when 'F' then 'Femmes' else 'Hommes' end", "Sexe"),
}


@dataclass(frozen=True)
class Periode:
    libelle: str
    debut: date
    fin: date

    @property
    def jours(self) -> int:
        return (self.fin - self.debut).days + 1

    @staticmethod
    def trimestre(code: str) -> "Periode":
        annee, t = int(code[:4]), int(code[-1])
        debut = date(annee, 3 * t - 2, 1)
        fin = (pd.Timestamp(debut) + pd.offsets.QuarterEnd(0)).date()
        return Periode(f"T{t} {annee}", debut, fin)

    @staticmethod
    def annee(annee: int) -> "Periode":
        return Periode(str(annee), date(annee, 1, 1), date(annee, 12, 31))

    def precedente(self) -> "Periode":
        decale = lambda d: d.replace(year=d.year - 1)
        libelle = self.libelle[:-4] + str(int(self.libelle[-4:]) - 1)
        return Periode(libelle, decale(self.debut), decale(self.fin))


def _filtre(p: Periode) -> dict:
    return {"debut": p.debut, "fin": p.fin}


def agreges(p: Periode, axe: str | None = None) -> pd.DataFrame:
    expr = AXES[axe][0] if axe else "'Ensemble'"
    return lire(f"""
        select {expr} as modalite,
               sum(a.jours_presence) as jours_presence,
               sum(a.jours_presence_etp) as jours_presence_etp,
               sum(a.jours_absence_sante) as jours_sante,
               sum(a.jours_maladie_ordinaire) as jours_mo,
               sum(a.jours_longue_maladie) as jours_longs,
               sum(a.jours_accident_service) as jours_acs,
               sum(a.jours_accident_trajet) as jours_atr,
               sum(a.jours_maladie_professionnelle) as jours_mpr,
               sum(a.jours_maternite + a.jours_paternite) as jours_parentalite,
               sum(a.jours_compressibles) as jours_compressibles,
               sum(a.arrets_sante) as arrets_sante,
               sum(a.arrets_maladie_ordinaire) as arrets_mo,
               sum(a.arrets_mo_courts) as arrets_mo_courts,
               sum(a.arrets_mo_1_3_jours) as arrets_mo_1_3,
               sum(a.arrets_accident_service) as arrets_acs,
               sum(a.cout_estime_absences) as cout
        from marts.agg_absenteisme_mensuel a
        join marts.dim_direction d using (code_direction)
        where a.mois between :debut and :fin
        group by 1 order by 1""", **_filtre(p))


def exposition_duree(p: Periode, axe: str | None = None) -> pd.DataFrame:
    expr = AXES[axe][0].replace("a.", "x.") if axe else "'Ensemble'"
    jointure_direction = "join marts.dim_direction d using (code_direction)"
    exposition = lire(f"""
        with x as (
            select e.agent_id, e.mois, p.categorie, p.filiere, p.dga, p.code_direction, ag.sexe,
                   {_tranche_age_sql("e.mois")} as tranche_age
            from intermediaire.int_affectations_mois e
            join marts.dim_poste p using (poste_id)
            join marts.dim_agent ag using (agent_id)
            where e.emploi_permanent and e.mois between :debut and :fin
        ), presents as (
            -- situation de l'agent au dernier mois de présence dans la période
            select distinct on (agent_id) * from x order by agent_id, mois desc
        ), absents as (
            select distinct am.agent_id
            from marts.fct_absences_mensuelles am
            join marts.fct_arrets r using (arret_id)
            where am.raison_sante and r.emploi_permanent and am.mois between :debut and :fin
        )
        select {expr} as modalite,
               count(*) as agents_presents,
               count(ab.agent_id) as agents_absents
        from presents x {jointure_direction}
        left join absents ab using (agent_id)
        group by 1""", **_filtre(p))
    expr_r = AXES[axe][0].replace("a.", "r.") if axe else "'Ensemble'"
    if axe == "tranche_age":
        expr_r = _tranche_age_expr("r.age_debut_arret")
    duree = lire(f"""
        select {expr_r} as modalite, avg(r.duree_jours) as duree_moyenne, count(*) as arrets_debutes
        from marts.fct_arrets r {jointure_direction}
        where r.raison_sante and r.emploi_permanent and r.date_debut between :debut and :fin
        group by 1""", **_filtre(p))
    return exposition.merge(duree, on="modalite", how="outer")


def _tranche_age_expr(age: str) -> str:
    return (f"case when {age} < 30 then 'Moins de 30 ans' when {age} < 40 then '30 à 39 ans' "
            f"when {age} < 50 then '40 à 49 ans' when {age} < 55 then '50 à 54 ans' "
            f"when {age} < 60 then '55 à 59 ans' else '60 ans et plus' end")


def _tranche_age_sql(mois: str) -> str:
    return _tranche_age_expr(f"floor(({mois} - ag.mois_naissance) / 365.25)")


def indicateurs(p: Periode, axe: str | None = None) -> pd.DataFrame:
    a = agreges(p, axe).merge(exposition_duree(p, axe), on="modalite", how="left")
    effectif_moyen = a.jours_presence / p.jours
    heures = a.jours_presence_etp / 365 * HEURES_ANNUELLES
    sortie = pd.DataFrame({
        "modalite": a.modalite,
        "effectif_moyen": effectif_moyen,
        "taux_absenteisme": a.jours_sante / a.jours_presence,
        "taux_maladie_ordinaire": a.jours_mo / a.jours_presence,
        "taux_compressible": a.jours_compressibles / a.jours_presence,
        "taux_global_avec_parentalite": (a.jours_sante + a.jours_parentalite) / a.jours_presence,
        "frequence_pour_100": 100 * a.arrets_sante / effectif_moyen,
        "taux_exposition": a.agents_absents / a.agents_presents,
        "duree_moyenne_arret": a.duree_moyenne,
        "part_arrets_courts_mo": a.arrets_mo_courts / a.arrets_mo.where(a.arrets_mo > 0),
        "part_arrets_1_3_jours_mo": a.arrets_mo_1_3 / a.arrets_mo.where(a.arrets_mo > 0),
        "jours_par_agent": a.jours_sante / effectif_moyen,
        "taux_frequence_at": a.arrets_acs * 1e6 / heures,
        "taux_gravite_at": a.jours_acs * 1e3 / heures,
        "cout_estime": a.cout,
        "cout_par_agent": a.cout / effectif_moyen,
        "jours_sante": a.jours_sante,
        "arrets_sante": a.arrets_sante,
    })
    return sortie


def par_motif(p: Periode) -> pd.DataFrame:
    jours = lire("""
        select am.groupe_motif as modalite, sum(am.jours_absence) as jours_absence, sum(am.cout_estime) as cout
        from marts.fct_absences_mensuelles am
        join marts.fct_arrets r using (arret_id)
        where r.emploi_permanent and am.mois between :debut and :fin
        group by 1""", **_filtre(p))
    arrets = lire("""
        select groupe_motif as modalite, count(*) as arrets, avg(duree_jours) as duree_moyenne
        from marts.fct_arrets
        where emploi_permanent and date_debut between :debut and :fin
        group by 1""", **_filtre(p))
    presence = lire("select sum(jours_presence) as j from marts.agg_absenteisme_mensuel where mois between :debut and :fin",
                    **_filtre(p)).j.iloc[0]
    t = jours.merge(arrets, on="modalite", how="outer").fillna({"arrets": 0})
    t["taux"] = t.jours_absence / presence
    t["frequence_pour_100"] = 100 * t.arrets / (presence / p.jours)
    t["part_jours"] = t.jours_absence / t.jours_absence.sum()
    ordre = ["Maladie ordinaire", "Longue maladie, longue durée, grave maladie", "Accident de service ou du travail",
             "Accident de trajet", "Maladie professionnelle", "Maternité", "Paternité"]
    t["ordre"] = t.modalite.map({m: i for i, m in enumerate(ordre)})
    return t.sort_values("ordre").drop(columns="ordre").reset_index(drop=True)


def serie_mensuelle(debut: date, fin: date) -> pd.DataFrame:
    return lire("""
        select m.mois, m.libelle_mois, m.code_trimestre,
               sum(a.jours_absence_sante)::numeric / sum(a.jours_presence) as taux_absenteisme,
               sum(a.jours_maladie_ordinaire)::numeric / sum(a.jours_presence) as taux_maladie_ordinaire,
               100.0 * sum(a.arrets_sante) / (sum(a.jours_presence) / max(m.jours_mois)) as frequence_pour_100
        from marts.agg_absenteisme_mensuel a join marts.dim_mois m using (mois)
        where a.mois between :debut and :fin
        group by m.mois, m.libelle_mois, m.code_trimestre order by m.mois""", debut=debut, fin=fin)


def delais_saisie(p: Periode) -> dict:
    d = lire("""
        select avg(case when delai_saisie_jours > 15 then 1.0 else 0 end) as part_tardive,
               percentile_cont(0.5) within group (order by delai_saisie_jours) as mediane
        from marts.fct_arrets where date_debut between :debut and :fin""", **_filtre(p))
    return d.iloc[0].to_dict()


def standardisation_directions(p: Periode) -> pd.DataFrame:
    """Indice comparatif d'absentéisme par direction, corrigé de la structure par catégorie (standardisation indirecte).

    Taux attendu d'une direction : taux de chaque catégorie dans l'ensemble de la collectivité, pondéré par les jours
    de présence de la direction dans cette catégorie. Indice = taux observé / taux attendu (1 = niveau de la collectivité
    à structure égale).
    """
    t = lire("""
        select d.nom_direction as modalite, a.categorie,
               sum(a.jours_presence) as jours_presence, sum(a.jours_absence_sante) as jours_sante
        from marts.agg_absenteisme_mensuel a join marts.dim_direction d using (code_direction)
        where a.mois between :debut and :fin group by 1, 2""", **_filtre(p))
    taux_cat = t.groupby("categorie").jours_sante.sum() / t.groupby("categorie").jours_presence.sum()
    t["attendus"] = t.jours_presence * t.categorie.map(taux_cat)
    g = t.groupby("modalite")[["jours_presence", "jours_sante", "attendus"]].sum()
    sortie = pd.DataFrame({
        "taux_observe": g.jours_sante / g.jours_presence,
        "taux_attendu": g.attendus / g.jours_presence,
        "effectif_moyen": g.jours_presence / p.jours,
    })
    sortie["indice_comparatif"] = sortie.taux_observe / sortie.taux_attendu
    return sortie.reset_index()
