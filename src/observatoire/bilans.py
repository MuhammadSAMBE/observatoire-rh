"""Bilans trimestriel et annuel de l'absentéisme : classeurs Excel générés depuis l'infocentre."""

import json
from datetime import date

import pandas as pd
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.label import DataLabelList

from observatoire.charte import nombre, pourcent
from observatoire.config import LIVRABLES, parametres
from observatoire.excel import Classeur, styliser
from observatoire.indicateurs import (AXES, Periode, delais_saisie, indicateurs, par_motif, serie_mensuelle,
                                      standardisation_directions)

DOSSIER = LIVRABLES / "bilans"
SOURCE = ("Département fictif, infocentre RH (marts Absences et Effectifs, extraction du SIRH), agents sur emploi permanent. "
          "Données simulées.")

# indicateur : (libellé, format Excel, sens favorable de l'évolution)
LIBELLES = {
    "effectif_moyen": ("Effectif moyen sur emploi permanent", "#,##0", None),
    "taux_absenteisme": ("Taux d'absentéisme pour raison de santé", "0.0%", -1),
    "taux_maladie_ordinaire": ("dont maladie ordinaire", "0.0%", -1),
    "taux_compressible": ("Taux d'absentéisme compressible", "0.0%", -1),
    "taux_global_avec_parentalite": ("Taux global, maternité et paternité comprises", "0.0%", None),
    "frequence_pour_100": ("Fréquence : arrêts pour 100 agents", "0.0", -1),
    "taux_exposition": ("Taux d'exposition : part des agents arrêtés au moins une fois", "0.0%", -1),
    "duree_moyenne_arret": ("Durée moyenne d'un arrêt (jours)", "0.0", -1),
    "part_arrets_courts_mo": ("Part des arrêts courts (7 jours ou moins) en maladie ordinaire", "0.0%", None),
    "part_arrets_1_3_jours_mo": ("dont arrêts de 1 à 3 jours", "0.0%", None),
    "jours_par_agent": ("Jours d'absence par agent", "0.0", -1),
    "taux_frequence_at": ("Taux de fréquence des accidents de service", "0.0", -1),
    "taux_gravite_at": ("Taux de gravité des accidents de service", "0.00", -1),
    "cout_estime": ("Coût direct estimé (euros)", "#,##0", -1),
    "cout_par_agent": ("Coût direct estimé par agent (euros)", "#,##0", -1),
}
COLONNES_AXES = ["effectif_moyen", "taux_absenteisme", "taux_maladie_ordinaire", "frequence_pour_100",
                 "taux_exposition", "duree_moyenne_arret", "part_arrets_courts_mo", "jours_par_agent", "cout_estime"]


def _etiquettes(format_nombre: str) -> DataLabelList:
    etiquettes = DataLabelList()
    etiquettes.showVal = True
    for attribut in ("showSerName", "showCatName", "showLegendKey", "showPercent", "showLeaderLines"):
        setattr(etiquettes, attribut, False)
    etiquettes.numFmt = format_nombre
    return etiquettes


def _ecart(v: float, vc: float, fmt: str) -> float | None:
    if vc is None or pd.isna(vc) or pd.isna(v):
        return None
    return 100 * (v - vc) if "%" in fmt else v - vc


def _fmt_ecart(fmt: str) -> str:
    # écarts en points pour les taux, en valeur pour le reste
    return '+0.0" pt";-0.0" pt";0.0" pt"' if "%" in fmt else ("+#,##0;-#,##0;0" if "#" in fmt else "+0.0;-0.0;0.0")


def _points(ecart: float) -> str:
    return f"{'+' if ecart > 0 else ''}{nombre(100 * ecart, 1)} point{'s' if abs(100 * ecart) >= 2 else ''}"


def feuille_synthese(cl: Classeur, ind: pd.Series, ind_c: pd.Series, serie: pd.DataFrame, motifs: pd.DataFrame) -> None:
    f = cl.feuille("Synthèse", f"Période : {cl.p.libelle} ({cl.p.debut:%d/%m/%Y} au {cl.p.fin:%d/%m/%Y}), "
                               f"comparaison avec {cl.c.libelle}")
    lignes = []
    for cle, (libelle, fmt, _) in LIBELLES.items():
        v, vc = float(ind[cle]), float(ind_c[cle])
        lignes.append([libelle, v, vc, _ecart(v, vc, fmt)])
    taux, taux_c = float(ind["taux_absenteisme"]), float(ind_c["taux_absenteisme"])
    # chaque ligne a ses propres formats : on écrit le tableau puis on applique les formats ligne par ligne
    _, premiere, _ = f.tableau(
        f"Principaux indicateurs d'absentéisme, {cl.p.libelle} et {cl.c.libelle}",
        ["Indicateur", cl.p.libelle, cl.c.libelle, "Écart"], lignes, [None, "0.0", "0.0", "0.0"], SOURCE,
        note="écart en points pour les taux, en valeur pour les autres indicateurs. Définitions dans l'onglet Méthodologie.",
        lecture=f"sur la période {cl.p.libelle}, le taux d'absentéisme pour raison de santé est de {pourcent(taux)}, "
                f"contre {pourcent(taux_c)} sur la période {cl.c.libelle}, soit un écart de {_points(taux - taux_c)}.",
        largeurs=[56, 14, 14, 14], gras={1})
    for i, (cle, (_, fmt, _)) in enumerate(LIBELLES.items()):
        for j, format_cellule in enumerate([fmt, fmt, _fmt_ecart(fmt)]):
            f.ws.cell(premiere + i, 3 + j).number_format = format_cellule

    ws, entete, fin = cl.donnees_graphique(f"Graphique {cl.graphiques + 1}", ["Mois", "Taux d'absentéisme"],
                                           [[r.libelle_mois, float(r.taux_absenteisme)] for r in serie.itertuples()], [None, "0.0%"])
    graphique = LineChart()
    graphique.height, graphique.width = 7.5, 17
    graphique.add_data(Reference(ws, min_col=3, min_row=entete, max_row=fin), titles_from_data=True)
    graphique.set_categories(Reference(ws, min_col=2, min_row=entete + 1, max_row=fin))
    styliser(graphique, "0%")
    graphique.x_axis.tickLblSkip = 3
    maxi = serie.loc[serie.taux_absenteisme.idxmax()]
    f.graphique(graphique, "Taux d'absentéisme mensuel pour raison de santé", SOURCE,
                lecture=f"le taux mensuel le plus élevé de la série est atteint en {maxi.libelle_mois} ({pourcent(float(maxi.taux_absenteisme))}).")

    ws, entete, fin = cl.donnees_graphique(f"Graphique {cl.graphiques + 1}", ["Motif", "Part des jours d'absence"],
                                           [[r.modalite, float(r.part_jours)] for r in motifs.itertuples()], [None, "0.0%"])
    barres = BarChart()
    barres.type = "bar"
    barres.height, barres.width = 7.5, 17
    barres.x_axis.scaling.orientation = "maxMin"
    barres.add_data(Reference(ws, min_col=3, min_row=entete, max_row=fin), titles_from_data=True)
    barres.set_categories(Reference(ws, min_col=2, min_row=entete + 1, max_row=fin))
    styliser(barres, "0%")
    barres.dataLabels = _etiquettes("0%")
    barres.gapWidth = 60
    premier = motifs.iloc[0]
    f.graphique(barres, "Répartition des jours d'absence par motif", SOURCE,
                lecture=f"{premier.modalite.lower()} représente {pourcent(float(premier.part_jours), 0)} des jours d'absence de la période.")


def feuille_axe(cl: Classeur, axe: str, actuel: pd.DataFrame, compare: pd.DataFrame) -> None:
    libelle_axe = AXES[axe][1]
    f = cl.feuille(f"Par {libelle_axe.lower()}", f"{libelle_axe}, {cl.p.libelle} (comparaison {cl.c.libelle} pour le taux)")
    supplement = "indice_comparatif" in actuel.columns
    entetes = [libelle_axe] + [LIBELLES[c][0] for c in COLONNES_AXES] + [f"Taux {cl.c.libelle}", "Écart de taux"]
    formats = [None] + [LIBELLES[c][1] for c in COLONNES_AXES] + ["0.0%", _fmt_ecart("0.0%")]
    if supplement:
        entetes += ["Taux attendu à structure par catégorie identique", "Indice comparatif (1 = collectivité)"]
        formats += ["0.0%", "0.00"]
    compare = compare.set_index("modalite")
    ordre = actuel.sort_values("taux_absenteisme", ascending=False) if axe == "direction" else actuel
    lignes = []
    for r in ordre.itertuples():
        taux_c = compare.taux_absenteisme.get(r.modalite)
        valeurs = [r.modalite] + [getattr(r, c) for c in COLONNES_AXES] + [taux_c, _ecart(r.taux_absenteisme, taux_c, "0.0%")]
        if supplement:
            valeurs += [r.taux_attendu, r.indice_comparatif]
        lignes.append(valeurs)
    haut = actuel.loc[actuel.taux_absenteisme.idxmax()]
    bas = actuel.loc[actuel.taux_absenteisme.idxmin()]
    note = ("indice comparatif : taux observé divisé par le taux attendu si chaque catégorie de la direction avait "
            "le taux de la collectivité (standardisation indirecte). Au-dessus de 1, l'écart ne s'explique pas par la "
            "seule structure par catégorie.") if supplement else None
    entete, premiere, derniere = f.tableau(
        f"Indicateurs d'absentéisme par {libelle_axe.lower()}, {cl.p.libelle}", entetes, lignes, formats, SOURCE, note=note,
        lecture=f"le taux d'absentéisme pour raison de santé va de {pourcent(float(bas.taux_absenteisme))} "
                f"({bas.modalite}) à {pourcent(float(haut.taux_absenteisme))} ({haut.modalite}).",
        largeurs=[44] + [14] * (len(entetes) - 1))
    n = len(lignes)
    graphique = BarChart()
    graphique.type = "bar"
    graphique.height, graphique.width = max(6, 0.65 * n + 2), 18
    graphique.x_axis.scaling.orientation = "maxMin"
    graphique.add_data(Reference(f.ws, min_col=4, min_row=entete, max_row=derniere), titles_from_data=True)
    graphique.set_categories(Reference(f.ws, min_col=2, min_row=premiere, max_row=derniere))
    styliser(graphique, "0%")
    graphique.dataLabels = _etiquettes("0.0%")
    graphique.gapWidth = 50
    f.graphique(graphique, f"Taux d'absentéisme pour raison de santé par {libelle_axe.lower()}, {cl.p.libelle}", SOURCE)


def feuille_motifs(cl: Classeur, motifs: pd.DataFrame, motifs_c: pd.DataFrame) -> None:
    f = cl.feuille("Par motif", f"Motifs d'absence, {cl.p.libelle}")
    entetes = ["Motif", "Jours d'absence", "Part des jours", "Taux", f"Taux {cl.c.libelle}", "Arrêts débutés",
               "Arrêts pour 100 agents", "Durée moyenne (jours)", "Coût direct estimé (euros)"]
    taux_c = motifs_c.set_index("modalite").taux
    lignes = [[r.modalite, r.jours_absence, r.part_jours, r.taux, taux_c.get(r.modalite), r.arrets, r.frequence_pour_100,
               r.duree_moyenne, r.cout] for r in motifs.itertuples()]
    premier = motifs.iloc[0]
    f.tableau(f"Absences par motif, {cl.p.libelle}", entetes, lignes,
              [None, "#,##0", "0.0%", "0.00%", "0.00%", "#,##0", "0.0", "0.0", "#,##0"], SOURCE,
              note="maternité et paternité figurent pour information : elles sont exclues du taux d'absentéisme pour raison de santé.",
              lecture=f"{premier.modalite.lower()} représente {pourcent(float(premier.part_jours), 0)} des jours d'absence, "
                      f"soit {nombre(float(premier.jours_absence))} jours.",
              largeurs=[46] + [15] * (len(entetes) - 1))


def feuille_evolution(cl: Classeur, serie: pd.DataFrame, trimestres: pd.DataFrame) -> None:
    f = cl.feuille("Évolution", "Séries mensuelles et trimestrielles sur la période disponible")
    dernier = trimestres.iloc[-1]
    entete, premiere, derniere = f.tableau(
        "Indicateurs trimestriels d'absentéisme", ["Trimestre", "Taux d'absentéisme", "Arrêts pour 100 agents",
                                                    "Durée moyenne (jours)"],
        [[r.trimestre, r.taux_absenteisme, r.frequence_pour_100, r.duree_moyenne_arret] for r in trimestres.itertuples()],
        [None, "0.0%", "0.0", "0.0"], SOURCE,
        lecture=f"au trimestre {dernier.trimestre}, le taux d'absentéisme pour raison de santé est de "
                f"{pourcent(float(dernier.taux_absenteisme))}.",
        largeurs=[16, 16, 16, 16, 16])
    graphique = LineChart()
    graphique.height, graphique.width = 7.5, 18
    graphique.add_data(Reference(f.ws, min_col=3, min_row=entete, max_row=derniere), titles_from_data=True)
    graphique.set_categories(Reference(f.ws, min_col=2, min_row=premiere, max_row=derniere))
    styliser(graphique, "0.0%")
    f.graphique(graphique, "Taux d'absentéisme pour raison de santé par trimestre", SOURCE)
    f.tableau("Indicateurs mensuels d'absentéisme", ["Mois", "Trimestre", "Taux d'absentéisme", "dont maladie ordinaire",
                                                      "Arrêts pour 100 agents"],
              [[r.libelle_mois, r.code_trimestre, float(r.taux_absenteisme), float(r.taux_maladie_ordinaire),
                float(r.frequence_pour_100)] for r in serie.itertuples()],
              [None, None, "0.0%", "0.0%", "0.0"], SOURCE,
              note="les chiffres du dernier mois sont provisoires et seront consolidés dans le bilan suivant.",
              lecture=f"en {serie.iloc[-1].libelle_mois}, le taux d'absentéisme pour raison de santé est de "
                      f"{pourcent(float(serie.iloc[-1].taux_absenteisme))}.")


METHODOLOGIE = [
    ("Périmètre", "Agents sur emploi permanent : fonctionnaires titulaires et stagiaires, contractuels sur emploi permanent. "
                  "Les contractuels recrutés pour un remplacement ou un besoin temporaire sont exclus."),
    ("Source", "Infocentre RH (marts dbt Absences et Effectifs), alimenté par l'extraction SIRH du dernier jour du mois suivant la période. "
               "Les données de ce classeur sont simulées : elles ne décrivent aucune collectivité réelle."),
    ("Taux d'absentéisme", "Jours calendaires d'absence pour raison de santé divisés par les jours calendaires de présence sous contrat. "
                           "Raison de santé : maladie ordinaire, longue maladie, longue durée, grave maladie, accident de service ou du travail, "
                           "accident de trajet, maladie professionnelle. Maternité et paternité sont présentées à part."),
    ("Taux compressible", "Même calcul limité à la maladie ordinaire et aux accidents (service et trajet), absences sur lesquelles la prévention a le plus de prise."),
    ("Fréquence", "Nombre d'arrêts pour raison de santé débutés dans la période, pour 100 agents en effectif moyen. "
                  "Un arrêt initial et ses prolongations contiguës comptent pour un seul arrêt."),
    ("Taux d'exposition", "Part des agents présents dans la période qui ont eu au moins un jour d'absence pour raison de santé."),
    ("Durée moyenne", "Durée moyenne, prolongations comprises, des arrêts débutés dans la période. Les arrêts encore en cours sont comptés avec leur date de fin prévisionnelle."),
    ("Arrêts courts", "Arrêts de maladie ordinaire de 7 jours ou moins. Le sous-indicateur 1 à 3 jours suit les arrêts concernés par le jour de carence."),
    ("Jours par agent", "Jours calendaires d'absence pour raison de santé divisés par l'effectif moyen. Ce chiffre n'est pas comparable aux 13,3 jours publiés par la DGAFP "
                        "pour la fonction publique territoriale en 2024 : la DGAFP exploite l'enquête Emploi de l'INSEE (absences déclarées par les agents), "
                        "et non les arrêts enregistrés dans un SIRH en jours calendaires."),
    ("Accidents de service", "Taux de fréquence : accidents avec arrêt x 1 000 000 / heures théoriques travaillées. "
                             "Taux de gravité : jours d'arrêt x 1 000 / heures théoriques. Heures théoriques : ETP x 1 607 heures par an."),
    ("Coût direct estimé", "Coût employeur journalier de l'agent (rémunération brute et charges patronales du mois, après retenues) multiplié par ses jours d'absence. "
                           "Ni le coût des remplacements ni les coûts indirects (désorganisation, heures supplémentaires des collègues) ne sont inclus. "
                           "Rupture de série en mars 2025 : depuis le 1er mars 2025, le congé de maladie ordinaire des fonctionnaires est rémunéré à 90 % "
                           "les trois premiers mois (loi n° 2025-127), ce qui réduit le coût estimé à nombre de jours égal."),
    ("Secret statistique", "Aucun résultat n'est publié pour un groupe de moins de 5 agents. Les axes de ce classeur portent tous sur des groupes plus larges."),
    ("Références", "Panorama Relyens 2026 (données 2025) : taux de 9,8 % et durée moyenne d'arrêt de 56 jours pour les agents territoriaux affiliés à la CNRACL. "
                   "Les écarts de périmètre et de méthode limitent la comparaison."),
]


def feuille_methodologie(cl: Classeur, saisie: dict) -> None:
    f = cl.feuille("Méthodologie", "Définitions, sources et limites")
    lignes = METHODOLOGIE + [("Qualité des données",
                              f"Délai médian de saisie des arrêts : {saisie['mediane']:.0f} jours ; "
                              f"{100 * saisie['part_tardive']:.1f} % des arrêts saisis plus de 15 jours après leur début. "
                              "Les chiffres du dernier mois sont provisoires et seront consolidés dans le bilan suivant.")]
    f.tableau("Définitions et règles de calcul des indicateurs", ["Notion", "Définition et règle de calcul"],
              [list(l) for l in lignes], [None, None], "Département fictif, service Études et Données ; docs/indicateurs.md.",
              lecture="chaque ligne définit une notion utilisée dans les onglets précédents.", largeurs=[26, 110])


def _trimestres(jusqua: str) -> pd.DataFrame:
    codes = [f"{a}T{t}" for a in range(2023, 2027) for t in range(1, 5) if f"{a}T{t}" <= jusqua]
    lignes = []
    for code in codes:
        i = indicateurs(Periode.trimestre(code)).iloc[0]
        lignes.append({"trimestre": code, "taux_absenteisme": i.taux_absenteisme,
                       "frequence_pour_100": i.frequence_pour_100, "duree_moyenne_arret": i.duree_moyenne_arret})
    return pd.DataFrame(lignes)


def produire_bilan(periode: Periode, type_bilan: str) -> dict:
    comparaison = periode.precedente()
    titre = f"Bilan {type_bilan} de l'absentéisme, {periode.libelle}"
    cl = Classeur(titre)
    cl.p, cl.c = periode, comparaison
    ind, ind_c = indicateurs(periode).iloc[0], indicateurs(comparaison).iloc[0]
    debut_serie = date(periode.fin.year - 2, periode.fin.month, 1) if type_bilan == "annuel" else date(periode.fin.year - 1, 1, 1)
    serie = serie_mensuelle(max(debut_serie, date(2023, 1, 1)), periode.fin)
    motifs, motifs_c = par_motif(periode), par_motif(comparaison)
    feuille_synthese(cl, ind, ind_c, serie, motifs)
    axes = {}
    for axe in ("categorie", "filiere", "direction", "tranche_age"):
        axes[axe] = indicateurs(periode, axe)
        if axe == "direction":
            std = standardisation_directions(periode)[["modalite", "taux_attendu", "indice_comparatif"]]
            axes[axe] = axes[axe].merge(std, on="modalite", how="left")
        feuille_axe(cl, axe, axes[axe], indicateurs(comparaison, axe))
    feuille_motifs(cl, motifs, motifs_c)
    code_fin = f"{periode.fin.year}T{(periode.fin.month - 1) // 3 + 1}"
    trimestres = _trimestres(code_fin)
    feuille_evolution(cl, serie_mensuelle(date(2023, 1, 1), periode.fin), trimestres)
    saisie = delais_saisie(periode)
    feuille_methodologie(cl, saisie)
    DOSSIER.mkdir(parents=True, exist_ok=True)
    nom = f"bilan_absenteisme_{periode.libelle.replace(' ', '_')}"
    cl.enregistrer(DOSSIER / f"{nom}.xlsx")
    resume = {
        "periode": periode.libelle, "comparaison": comparaison.libelle, "type": type_bilan,
        "indicateurs": ind.drop("modalite").to_dict(), "indicateurs_comparaison": ind_c.drop("modalite").to_dict(),
        "axes": {k: v.to_dict("records") for k, v in axes.items()},
        "motifs": motifs.to_dict("records"), "motifs_comparaison": motifs_c.to_dict("records"),
        "serie": serie.assign(mois=serie.mois.astype(str)).to_dict("records"),
        "trimestres": trimestres.to_dict("records"), "saisie": saisie,
    }
    (DOSSIER / f"{nom}.json").write_text(json.dumps(resume, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(f"  {nom}.xlsx")
    return resume


def produire_tout() -> None:
    p = parametres()["bilans"]
    produire_bilan(Periode.trimestre(p["trimestriel"]), "trimestriel")
    produire_bilan(Periode.annee(p["annuel"]), "annuel")


if __name__ == "__main__":
    produire_tout()
