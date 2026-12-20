"""Exports agrégés : jeu open data, données des applications, diagnostic organisationnel."""

import json

import numpy as np
import pandas as pd
import yaml

from observatoire.base import lire
from observatoire.config import LIVRABLES, RACINE, parametres
from observatoire.confidentialite import SEUIL, appliquer_secret, verifier_secret

OPEN_DATA = LIVRABLES / "open_data"
SHINY = RACINE / "apps" / "shiny_prospective" / "donnees"
STREAMLIT = RACINE / "apps" / "streamlit_impact" / "donnees"
DIAG = LIVRABLES / "diagnostic_organisationnel"
DERNIER = "(select max(mois) from marts.dim_mois)"


# Open data

def jeu_open_data() -> pd.DataFrame:
    t = lire("""
        select m.code_trimestre as trimestre, a.dga, d.nom_direction as direction, a.categorie,
               sum(a.jours_presence) as jours_presence, sum(a.jours_absence_sante) as jours_absence_sante,
               sum(a.arrets_sante) as arrets_sante
        from marts.agg_absenteisme_mensuel a
        join marts.dim_mois m using (mois)
        join marts.dim_direction d using (code_direction)
        group by 1, 2, 3, 4 order by 1, 2, 3, 4""")
    jours_trimestre = lire("select code_trimestre as trimestre, sum(jours_mois) as jours from marts.dim_mois group by 1")
    t = t.merge(jours_trimestre, on="trimestre")
    t["effectif_moyen"] = (t.jours_presence / t.jours).round(1)
    t["jours_absence_sante"] = t.jours_absence_sante.round().astype(int)
    t["taux_absenteisme_sante"] = (t.jours_absence_sante / t.jours_presence).round(4)
    t["arrets_pour_100_agents"] = (100 * t.arrets_sante / t.effectif_moyen).round(1)
    t = t[["trimestre", "dga", "direction", "categorie", "effectif_moyen", "jours_absence_sante", "taux_absenteisme_sante",
           "arrets_pour_100_agents"]]
    t = appliquer_secret(t, "effectif_moyen", ["jours_absence_sante", "taux_absenteisme_sante", "arrets_pour_100_agents"],
                         groupe_secondaire=["trimestre", "direction"])
    for c in ["effectif_moyen", "jours_absence_sante", "taux_absenteisme_sante", "arrets_pour_100_agents"]:
        t[c] = t[c].replace("s", "")
    return t


SCHEMA_OPEN_DATA = {
    "name": "absenteisme-trimestriel-direction-categorie",
    "title": "Absentéisme trimestriel par direction et catégorie (Département fictif, données simulées)",
    "description": ("Agrégats trimestriels de l'absentéisme pour raison de santé des agents sur emploi permanent. "
                    "Secret statistique : les cellules de moins de 5 agents et, si nécessaire, une cellule complémentaire "
                    "de la même direction sont laissées vides."),
    "version": "1.0.0", "created": "2026-12-20", "licenses": [{"name": "etalab-2.0", "title": "Licence Ouverte / Open Licence version 2.0",
                                                               "path": "https://www.etalab.gouv.fr/licence-ouverte-open-licence/"}],
    "missingValues": [""],
    "fields": [
        {"name": "trimestre", "type": "string", "title": "Trimestre", "description": "Trimestre civil au format AAAAT1 à AAAAT4.",
         "constraints": {"required": True, "pattern": "^20[0-9]{2}T[1-4]$"}},
        {"name": "dga", "type": "string", "title": "Direction générale adjointe", "constraints": {"required": True}},
        {"name": "direction", "type": "string", "title": "Direction", "constraints": {"required": True}},
        {"name": "categorie", "type": "string", "title": "Catégorie hiérarchique", "constraints": {"required": True, "enum": ["A", "B", "C"]}},
        {"name": "effectif_moyen", "type": "number", "title": "Effectif moyen",
         "description": "Jours de présence des agents sur emploi permanent divisés par le nombre de jours du trimestre.",
         "constraints": {"minimum": 5}},
        {"name": "jours_absence_sante", "type": "integer", "title": "Jours d'absence pour raison de santé",
         "description": "Jours calendaires, hors maternité et paternité.", "constraints": {"minimum": 0}},
        {"name": "taux_absenteisme_sante", "type": "number", "title": "Taux d'absentéisme pour raison de santé",
         "description": "Jours d'absence pour raison de santé divisés par les jours de présence (valeur entre 0 et 1).",
         "constraints": {"minimum": 0, "maximum": 1}},
        {"name": "arrets_pour_100_agents", "type": "number", "title": "Arrêts pour 100 agents",
         "description": "Arrêts débutés dans le trimestre (prolongations exclues) pour 100 agents en effectif moyen.",
         "constraints": {"minimum": 0}},
        {"name": "secret_statistique", "type": "string", "title": "Secret statistique appliqué",
         "constraints": {"required": True, "enum": ["oui", "non"]}},
    ],
}


def exporter_open_data() -> None:
    OPEN_DATA.mkdir(parents=True, exist_ok=True)
    t = jeu_open_data()
    t.to_csv(OPEN_DATA / "absenteisme_trimestriel_direction_categorie.csv", index=False, encoding="utf-8")
    (OPEN_DATA / "schema.json").write_text(json.dumps(SCHEMA_OPEN_DATA, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  open data : {len(t)} lignes, {(t.secret_statistique == 'oui').sum()} cellules sous secret")


# Catalogue de métadonnées

def exporter_catalogue() -> None:
    catalogue = yaml.safe_load((RACINE / "docs" / "catalogue.yml").read_text(encoding="utf-8"))
    lignes = ["# Catalogue des données\n",
              "Généré depuis `docs/catalogue.yml` par `make etudes`. Chaque jeu est décrit selon les champs usuels du profil "
              "DCAT-AP (titre, description, producteur, couverture, fréquence, licence, niveau d'accès).\n"]
    for jeu in catalogue["jeux"]:
        lignes.append(f"\n## {jeu['titre']}\n")
        lignes.append(f"{jeu['description']}\n")
        lignes.append("| Champ | Valeur |\n|---|---|")
        for cle in ["identifiant", "producteur", "source", "emplacement", "couverture_temporelle", "couverture_spatiale",
                    "frequence", "licence", "acces", "contact"]:
            if cle in jeu:
                lignes.append(f"| {cle.replace('_', ' ').capitalize()} | {jeu[cle]} |")
    (RACINE / "docs" / "catalogue.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")


# Données de l'application prospective (Shiny)

def arrondi_aleatoire_5(valeurs: pd.Series, graine: int = 34) -> pd.Series:
    """Arrondi aléatoire non biaisé en base 5 : 7 devient 5 avec une probabilité de 3/5, 10 sinon."""
    rng = np.random.default_rng(graine)
    v = valeurs.to_numpy().astype(int)
    reste = v % 5
    haut = rng.random(len(v)) < reste / 5
    return pd.Series(v - reste + 5 * haut, index=valeurs.index)


def exporter_shiny() -> None:
    SHINY.mkdir(parents=True, exist_ok=True)
    cohortes = lire(f"""
        select least(greatest(e.age, 22), 66) as age, e.categorie, e.sexe, count(*) as agents, sum(e.etp) as etp
        from marts.fct_effectifs_mensuels e
        where e.emploi_permanent and e.mois = {DERNIER}
        group by 1, 2, 3 order by 1, 2, 3""")
    cohortes = _regrouper_ages(cohortes)
    assert verifier_secret(cohortes, "agents"), "cellule sous le seuil dans les cohortes"
    cohortes.to_csv(SHINY / "cohortes.csv", index=False)
    couts = lire("""
        select categorie, sum(cout_total) / sum(quotite) as cout_annuel_moyen_etp, count(distinct agent_id) as agents
        from marts.fct_remunerations_mensuelles
        where annee = 2025 and emploi_permanent
        group by 1""")
    couts["cout_annuel_moyen_etp"] = (couts.cout_annuel_moyen_etp * 12).round(0)
    couts[["categorie", "cout_annuel_moyen_etp"]].to_csv(SHINY / "couts_moyens.csv", index=False)
    masse = lire("""
        select annee, round((sum(cout_total) / 1e6)::numeric, 2) as masse_salariale_millions,
               round((sum(charges_patronales) / 1e6)::numeric, 2) as charges_millions
        from marts.fct_remunerations_mensuelles where annee between 2023 and 2025 group by 1 order by 1""")
    masse.to_csv(SHINY / "masse_salariale_historique.csv", index=False)
    base = lire("""
        select count(distinct agent_id) filter (where mois = '2025-12-01') as effectif,
               sum(cout_total) as masse_2025,
               sum(traitement_indiciaire + nbi) filter (where statut in ('Titulaire', 'Stagiaire')) as tib_titulaires_2025,
               sum(traitement_indiciaire + nbi + charges_patronales * (traitement_indiciaire + nbi) / nullif(brut_total, 0))
                   / sum(cout_total) as part_indiciaire
        from marts.fct_remunerations_mensuelles where annee = 2025 and emploi_permanent""").iloc[0]
    (SHINY / "base_2025.json").write_text(json.dumps({k: round(float(v), 4) for k, v in base.items()}, indent=2), encoding="utf-8")
    taux = lire("""
        with fenetres as (select d::date as debut from (values ('2024-09-01'), ('2025-09-01')) v(d)),
        pop as (
            select f.debut, e.agent_id, least(e.age, 65) as age
            from fenetres f join marts.fct_effectifs_mensuels e on e.mois = f.debut
            where e.emploi_permanent and e.age >= 58
        ), ret as (
            select distinct f.debut, m.agent_id from fenetres f join marts.fct_mouvements m
              on m.motif = 'Retraite' and m.date_mouvement > f.debut and m.date_mouvement <= f.debut + interval '12 months'
        )
        select p.age, count(*) as agents, count(r.agent_id) as departs,
               round(count(r.agent_id)::numeric / count(*), 3) as taux_depart
        from pop p left join ret r using (debut, agent_id) group by 1 order by 1""")
    assert verifier_secret(taux, "agents")
    taux.to_csv(SHINY / "taux_depart_observes.csv", index=False)
    sorties = lire("""
        select extract(year from date_mouvement)::int as annee, motif, count(*) as sorties
        from marts.fct_mouvements where sens = 'Sortie' and statut <> 'Contractuel non permanent' and motif <> 'Mutation interne'
        group by 1, 2 order by 1, 2""")
    sorties.to_csv(SHINY / "sorties_historiques.csv", index=False)
    parametres_app = {"taux_cnracl": parametres()["taux_cnracl_employeur"], "annee_depart": 2026,
                      "source": "Infocentre RH, situation au 30 septembre 2026 (données simulées)"}
    (SHINY / "parametres.json").write_text(json.dumps(parametres_app, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  shiny : {len(cohortes)} cohortes, toutes au-dessus du seuil de {SEUIL}")


def _regrouper_ages(cohortes: pd.DataFrame) -> pd.DataFrame:
    resultat = []
    for (cat, sexe), g in cohortes.groupby(["categorie", "sexe"]):
        g = g.sort_values("age").set_index("age")[["agents", "etp"]]
        # fusion des âges jeunes puis âgés dans leur voisin tant qu'une cellule est sous le seuil
        while len(g) > 1 and g.agents.iloc[0] < SEUIL:
            g.iloc[1] += g.iloc[0]
            g = g.iloc[1:]
        while len(g) > 1 and g.agents.iloc[-1] < SEUIL:
            g.iloc[-2] += g.iloc[-1]
            g = g.iloc[:-1]
        while (g.agents < SEUIL).any():
            i = int(np.argmin(g.agents.to_numpy()))
            j = i + 1 if i + 1 < len(g) else i - 1
            g.iloc[j] += g.iloc[i]
            g = g.drop(g.index[i])
        g = g.reset_index().assign(categorie=cat, sexe=sexe)
        resultat.append(g)
    sortie = pd.concat(resultat)[["age", "categorie", "sexe", "agents", "etp"]]
    sortie["etp"] = sortie.etp.round(1)
    return sortie.sort_values(["categorie", "sexe", "age"]).reset_index(drop=True)


# Données de l'étude d'impact (Streamlit)

def exporter_streamlit() -> None:
    STREAMLIT.mkdir(parents=True, exist_ok=True)
    flux = lire(f"""
        select e.code_commune_residence as code_commune, e.code_site, e.categorie,
               e.teletravail_jours_semaine as teletravail_jours, count(*) as agents
        from marts.fct_effectifs_mensuels e
        where e.emploi_permanent and e.mois = {DERNIER}
        group by 1, 2, 3, 4 order by 1, 2, 3, 4""")
    flux["agents"] = arrondi_aleatoire_5(flux.agents)
    flux = flux[flux.agents > 0]
    flux.to_csv(STREAMLIT / "flux_domicile_travail.csv", index=False)
    lire("select code_commune, code_site, duree_min, distance_km from referentiel.temps_trajet").to_csv(
        STREAMLIT / "temps_trajet.csv", index=False)
    lire("select code_site, nom_site, type_site, code_commune, longitude, latitude from referentiel.sites").to_csv(
        STREAMLIT / "sites.csv", index=False)
    lire("""select code_commune, nom_commune, code_territoire, nom_territoire, lon_centre, lat_centre, population
            from marts.dim_commune""").to_csv(STREAMLIT / "communes.csv", index=False)
    trajets = lire("""
        with presence as (
            select am.agent_id, am.affectation_id, am.poste_id, am.mois, am.jours_presence, p.categorie
            from intermediaire.int_affectations_mois am join marts.dim_poste p using (poste_id)
            where am.emploi_permanent and am.mois >= '2025-01-01' and am.mois < '2026-01-01'
        ), absence as (
            select affectation_id, mois, sum(jours_absence) filter (where raison_sante) as jours_sante,
                   sum(jours_absence) filter (where code_motif = 'MO') as jours_mo
            from marts.fct_absences_mensuelles group by 1, 2
        )
        select case when ap.duree_trajet_min < 15 then '1. moins de 15 min' when ap.duree_trajet_min < 30 then '2. 15 à 30 min'
                    when ap.duree_trajet_min < 45 then '3. 30 à 45 min' when ap.duree_trajet_min < 60 then '4. 45 à 60 min'
                    else '5. 60 min et plus' end as tranche_trajet,
               p.categorie, ag.teletravail_jours_semaine as teletravail_jours,
               count(distinct p.agent_id) as agents, sum(p.jours_presence) as jours_presence,
               coalesce(sum(a.jours_sante), 0) as jours_absence_sante, coalesce(sum(a.jours_mo), 0) as jours_maladie_ordinaire
        from presence p
        join intermediaire.int_agents_poste ap using (agent_id, poste_id)
        join marts.dim_agent ag using (agent_id)
        left join absence a using (affectation_id, mois)
        group by 1, 2, 3""")
    trajets = trajets[trajets.agents >= SEUIL]
    trajets.to_csv(STREAMLIT / "absenteisme_par_trajet.csv", index=False)
    print(f"  streamlit : {len(flux)} flux arrondis en base 5, {len(trajets)} cellules trajet x absentéisme")


# Diagnostic organisationnel

COLONNES_DIRECTION = {  # colonne : (libellé, format Excel)
    "dga": ("DGA", None), "direction": ("Direction", None), "code_direction": ("Code", None),
    "effectif": ("Agents", "#,##0"), "etp": ("ETP", "#,##0.0"), "taux_encadrement": ("Taux d'encadrement", "0.0%"),
    "age_moyen": ("Âge moyen", "0.0"), "part_55_ans_plus": ("Part des 55 ans et plus", "0.0%"),
    "part_femmes": ("Part des femmes", "0.0%"), "part_contractuels": ("Part des contractuels", "0.0%"),
    "part_categorie_a": ("Part de la catégorie A", "0.0%"), "part_categorie_c": ("Part de la catégorie C", "0.0%"),
    "postes_ouverts": ("Postes ouverts", "#,##0"), "postes_vacants": ("Postes vacants", "#,##0"),
    "taux_vacance": ("Taux de vacance", "0.0%"), "taux_rotation_12_mois": ("Sorties sur 12 mois, en part de l'effectif", "0.0%"),
    "agents_60_ans_plus": ("Agents de 60 ans et plus", "#,##0"),
}
COLONNES_SITE = {
    "territoire": ("Territoire", None), "type_site": ("Type de site", None), "site": ("Site", None),
    "effectif": ("Agents", "#,##0"), "etp": ("ETP", "#,##0.0"), "taux_encadrement": ("Taux d'encadrement", "0.0%"),
    "age_moyen": ("Âge moyen", "0.0"), "directions_presentes": ("Directions présentes", "0"),
    "secret_statistique": ("Secret statistique", None),
}


def classeur_diagnostic(par_direction: pd.DataFrame, par_site: pd.DataFrame, chemin) -> None:
    from observatoire.charte import nombre, pourcent
    from observatoire.confidentialite import MARQUE_SECRET
    from observatoire.excel import Classeur

    source = "Département fictif, infocentre RH (effectifs, postes et mouvements), situation au 30 septembre 2026. Données simulées."
    cl = Classeur("Diagnostic organisationnel au 30 septembre 2026")
    f = cl.feuille("Par direction", "Agents sur emploi permanent, postes et sorties par direction")
    plus_grande = par_direction.loc[par_direction.effectif.idxmax()]
    f.tableau("Effectifs, encadrement, âges et vacance des postes par direction",
              [COLONNES_DIRECTION[c][0] for c in par_direction.columns], par_direction.values.tolist(),
              [COLONNES_DIRECTION[c][1] for c in par_direction.columns], source,
              note="taux de vacance : postes budgétaires ouverts non pourvus ; sorties : départs définitifs sur douze mois "
                   "(retraite, mutation, démission, fin de contrat, disponibilité).",
              lecture=f"la {plus_grande.direction[0].lower()}{plus_grande.direction[1:]} compte {nombre(plus_grande.effectif)} agents "
                      f"et {pourcent(plus_grande.taux_vacance)} de postes vacants.",
              largeurs=[30, 40, 8] + [13] * (len(par_direction.columns) - 3))
    f = cl.feuille("Par site", "Agents sur emploi permanent par site d'affectation")
    publies = par_site[par_site.secret_statistique == "non"]
    plus_grand = publies.loc[pd.to_numeric(publies.effectif).idxmax()]
    f.tableau("Effectifs, encadrement et âge moyen par site",
              [COLONNES_SITE[c][0] for c in par_site.columns], par_site.values.tolist(),
              [COLONNES_SITE[c][1] for c in par_site.columns], source,
              note=f"secret statistique : les sites de moins de 5 agents sont marqués « {MARQUE_SECRET} ».",
              lecture=f"le site le plus important, {plus_grand.site}, compte {nombre(int(plus_grand.effectif))} agents.",
              largeurs=[22, 26, 40] + [12] * (len(par_site.columns) - 3))
    cl.enregistrer(chemin)


def diagnostic_organisationnel() -> dict[str, pd.DataFrame]:
    DIAG.mkdir(parents=True, exist_ok=True)
    par_direction = lire(f"""
        with eff as (
            select e.code_direction, count(*) as effectif, sum(e.etp) as etp,
                   avg(case when e.encadrant then 1.0 else 0 end) as taux_encadrement,
                   avg(e.age) as age_moyen, avg(case when e.age >= 55 then 1.0 else 0 end) as part_55_ans_plus,
                   avg(case when e.sexe = 'F' then 1.0 else 0 end) as part_femmes,
                   avg(case when e.statut = 'Contractuel permanent' then 1.0 else 0 end) as part_contractuels,
                   avg(case when e.categorie = 'A' then 1.0 else 0 end) as part_categorie_a,
                   avg(case when e.categorie = 'C' then 1.0 else 0 end) as part_categorie_c
            from marts.fct_effectifs_mensuels e where e.emploi_permanent and e.mois = {DERNIER} group by 1
        ), postes as (
            select code_direction, count(*) as postes_ouverts, count(*) filter (where not pourvu) as postes_vacants
            from marts.fct_postes_mensuels where mois = {DERNIER} group by 1
        ), sorties as (
            select p.code_direction, count(*) as sorties_12_mois
            from marts.fct_mouvements m join marts.dim_poste p using (poste_id)
            where m.sens = 'Sortie' and m.statut <> 'Contractuel non permanent' and m.motif <> 'Mutation interne'
              and m.date_mouvement > (select max(fin_mois) from marts.dim_mois) - interval '12 months'
            group by 1
        ), retraites as (
            select code_direction, count(*) filter (where age >= 60) as agents_60_ans_plus
            from marts.fct_effectifs_mensuels where emploi_permanent and mois = {DERNIER} group by 1
        )
        select d.dga, d.nom_direction as direction, eff.*, postes.postes_ouverts, postes.postes_vacants,
               postes.postes_vacants::numeric / postes.postes_ouverts as taux_vacance,
               coalesce(sorties.sorties_12_mois, 0)::numeric / eff.effectif as taux_rotation_12_mois,
               retraites.agents_60_ans_plus
        from eff join marts.dim_direction d using (code_direction)
        join postes using (code_direction) left join sorties using (code_direction) left join retraites using (code_direction)
        order by d.dga, d.nom_direction""")
    par_site = lire(f"""
        select s.nom_territoire as territoire, s.libelle_type_site as type_site, s.nom_site as site,
               count(*) as effectif, sum(e.etp) as etp,
               avg(case when e.encadrant then 1.0 else 0 end) as taux_encadrement, avg(e.age) as age_moyen,
               count(distinct e.code_direction) as directions_presentes
        from marts.fct_effectifs_mensuels e join marts.dim_site s using (code_site)
        where e.emploi_permanent and e.mois = {DERNIER}
        group by 1, 2, 3 order by 1, 2, 3""")
    par_site = appliquer_secret(par_site, "effectif", ["etp", "taux_encadrement", "age_moyen"])
    pyramide = lire(f"""
        select least(age, 67) as age, sexe, categorie, count(*) as agents
        from marts.fct_effectifs_mensuels where emploi_permanent and mois = {DERNIER} group by 1, 2, 3""")
    classeur_diagnostic(par_direction, par_site, DIAG / "diagnostic_organisationnel.xlsx")
    par_direction.to_csv(DIAG / "diagnostic_par_direction.csv", index=False)
    return {"direction": par_direction, "site": par_site, "pyramide": pyramide}


def produire() -> None:
    exporter_open_data()
    exporter_catalogue()
    exporter_shiny()
    exporter_streamlit()
    d = diagnostic_organisationnel()
    print(f"  diagnostic organisationnel : {len(d['direction'])} directions, {len(d['site'])} sites")


if __name__ == "__main__":
    produire()
