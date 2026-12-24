"""Synthèse de deux pages pour la direction générale."""

import json
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from observatoire import prospective
from observatoire.base import lire
from observatoire.charte import GRIS_FONCE, SERIES, appliquer_style, nombre, pourcent
from observatoire.config import EXTERNES, LIVRABLES
from observatoire.notes_bilans import REF_RELYENS, date_longue, points
from observatoire.notes_rendu import rendre

DOSSIER = LIVRABLES / "notes"
DERNIER = "(select max(mois) from marts.dim_mois)"


def chiffres() -> dict:
    eff = lire(f"""
        select count(*) as effectif, sum(etp) as etp, avg(age) as age_moyen,
               count(*) filter (where age >= 60) as agents_60_plus,
               avg((statut = 'Contractuel permanent')::int) as part_contractuels,
               avg(encadrant::int) as taux_encadrement
        from marts.fct_effectifs_mensuels where emploi_permanent and mois = {DERNIER}""").iloc[0]
    vac = lire(f"""
        select mois, avg((not pourvu)::int) as taux_vacance, count(*) filter (where not pourvu) as vacants
        from marts.fct_postes_mensuels where mois in ('2023-01-01', {DERNIER}) group by 1 order by 1""")
    territoires = pd.read_csv(LIVRABLES / "geo" / "synthese_territoires.csv").set_index("code_territoire")
    ofgl = pd.read_csv(EXTERNES / "ofgl_frais_personnel_departements.csv")
    ofgl = ofgl.pivot_table(index=["exer", "dep_code"], columns="agregat", values="montant").reset_index()
    ofgl["part"] = ofgl["Frais de personnel"] / ofgl["Dépenses de fonctionnement"]
    evol = ofgl.groupby("exer")["Frais de personnel"].sum()
    return {
        "annuel": json.loads((LIVRABLES / "bilans" / "bilan_absenteisme_2025.json").read_text(encoding="utf-8")),
        "trimestre": json.loads((LIVRABLES / "bilans" / "bilan_absenteisme_T3_2026.json").read_text(encoding="utf-8")),
        "effectifs": eff, "vacance": vac, "territoires": territoires,
        "ofgl_part_mediane": float(ofgl.loc[ofgl.exer == ofgl.exer.max(), "part"].median()),
        "ofgl_annee": int(ofgl.exer.max()),
        "ofgl_evolution": float(evol.iloc[-1] / evol.loc[2019] - 1),
        "prospective": prospective.synthese(),
    }


def figure_departs(p: dict, chemin: Path, etroit: bool = False) -> None:
    """Départs par année et par catégorie ; `etroit` : barres horizontales pour les petits écrans du site."""
    appliquer_style()
    d = p["departs"].pivot_table(index="annee", columns="categorie", values="departs").fillna(0)
    if etroit:
        fig, ax = plt.subplots(figsize=(3.6, 4.4))
        gauche = None
        for cat, couleur in zip(["A", "B", "C"], SERIES):
            ax.barh(d.index, d[cat], left=gauche, color=couleur, height=0.7, label=f"Catégorie {cat}")
            gauche = d[cat] if gauche is None else gauche + d[cat]
        for y, total in zip(d.index, d.sum(axis=1)):
            ax.text(total + 3, y, nombre(total), va="center", fontsize=8, color=GRIS_FONCE)
        ax.set_yticks(d.index)
        ax.invert_yaxis()
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x")
        ax.set_xlim(0, d.sum(axis=1).max() * 1.15)
        ax.legend(loc="upper left", bbox_to_anchor=(-0.18, -0.07), ncol=3, fontsize=7.5, handlelength=1, columnspacing=0.8)
        fig.savefig(chemin)
        plt.close(fig)
        return
    fig, ax = plt.subplots(figsize=(7.2, 2.2))
    bas = None
    for cat, couleur in zip(["A", "B", "C"], SERIES):
        ax.bar(d.index, d[cat], bottom=bas, color=couleur, width=0.7, label=f"Catégorie {cat}")
        bas = d[cat] if bas is None else bas + d[cat]
    for x, total in zip(d.index, d.sum(axis=1)):
        ax.text(x, total + 3, nombre(total), ha="center", fontsize=7.5, color=GRIS_FONCE)
    ax.set_xticks(d.index)
    ax.set_ylim(0, d.sum(axis=1).max() * 1.32)
    ax.legend(loc="upper left", ncol=3, fontsize=8)
    fig.savefig(chemin)
    plt.close(fig)


def ecrire() -> Path:
    c = chiffres()
    a, ac = c["annuel"]["indicateurs"], c["annuel"]["indicateurs_comparaison"]
    t, tc = c["trimestre"]["indicateurs"], c["trimestre"]["indicateurs_comparaison"]
    e, p = c["effectifs"], c["prospective"]
    masse = p["masse"].set_index("annee")
    base = p["base"]
    cnracl_2028 = masse.loc[2026:2028, "effet_cnracl"].sum()
    gvt_2028 = masse.loc[2026:2028, "effet_gvt"].sum()
    hausse_2028 = masse.loc[2028, "masse"] / base["masse_2025"] - 1
    vac0, vac1 = c["vacance"].iloc[0], c["vacance"].iloc[-1]
    directions = pd.DataFrame(c["annuel"]["axes"]["direction"])
    alerte_dir = directions[(directions.indice_comparatif >= 1.1) & (directions.effectif_moyen >= 150)] \
        .sort_values("effectif_moyen", ascending=False)
    petites = directions[(directions.indice_comparatif >= 1.1) & (directions.effectif_moyen < 150)]
    motifs = pd.DataFrame(c["annuel"]["motifs"]).set_index("modalite")
    part_mo = motifs.loc["Maladie ordinaire", "part_jours"]
    part_longs = motifs.loc["Longue maladie, longue durée, grave maladie", "part_jours"]
    terr = c["territoires"]
    cat5 = p["part_5_ans_par_categorie"]
    dep5c = p["departs_5_ans_par_categorie"]
    d = p["departs"].groupby("annee").departs.sum()

    chiffres_cles = "\n".join([
        f"| Agents sur emploi permanent | {nombre(e.effectif)} | {nombre(e.etp)} ETP au 30 septembre 2026 |",
        f"| Taux d'absentéisme 2025 | {pourcent(a['taux_absenteisme'])} | {points(a['taux_absenteisme'] - ac['taux_absenteisme'])} sur un an |",
        f"| Départs à la retraite d'ici 2031 | {nombre(round(p['departs_5_ans'], -1))} | {pourcent(p['part_5_ans'], 0)} des agents en poste |",
        f"| Cotisations CNRACL en 2028 | +{nombre(cnracl_2028 / 1e6, 1)} M€ | par rapport au taux de 2025 |",
    ])

    liste_alerte = ", ".join(f"{r.modalite[0].lower()}{r.modalite[1:]} (indice {nombre(r.indice_comparatif, 2)}, {nombre(r.effectif_moyen)} agents)"
                             for r in alerte_dir.itertuples())
    phrase_directions = (f"À structure par catégorie identique, une direction de taille importante se détache : {liste_alerte}. "
                         if len(alerte_dir) == 1 else
                         f"À structure par catégorie identique, plusieurs directions de taille importante se détachent : {liste_alerte}. "
                         if len(alerte_dir) else
                         "À structure par catégorie identique, aucune direction de plus de 150 agents ne dépasse de 10 % le taux attendu. ")
    if len(petites):
        noms = [f"la {m[0].lower()}{m[1:]}" for m in petites.modalite]
        liste = noms[0] if len(noms) == 1 else ", ".join(noms[:-1]) + " et " + noms[-1]
        phrase_directions += f"Les écarts de {liste} portent sur de petits effectifs et demandent confirmation sur plusieurs années."

    if t["taux_absenteisme"] > tc["taux_absenteisme"] + 0.002:
        alerte_trimestre = (f"Le troisième trimestre 2026 interrompt la baisse observée en 2025 ({points(t['taux_absenteisme'] - tc['taux_absenteisme'])} "
                            f"sur un an), avec des arrêts plus longs ({nombre(t['duree_moyenne_arret'], 1)} jours contre "
                            f"{nombre(tc['duree_moyenne_arret'], 1)}) : la tendance reste à confirmer au quatrième trimestre.")
    else:
        alerte_trimestre = (f"La durée moyenne des arrêts ({nombre(a['duree_moyenne_arret'], 1)} jours) ne baisse pas avec leur fréquence : "
                            "les arrêts longs pèsent de plus en plus dans les jours perdus.")
    principale = alerte_dir.iloc[0].modalite if len(alerte_dir) else "Direction des routes"
    direction_prioritaire = principale[0].lower() + principale[1:]
    contenu = f"""
# Constats

Tableau : Chiffres clés de la collectivité

| Indicateur | Valeur | Précision |
|------------------------------------------|--------------:|------------------------------|
{chiffres_cles}

Sources : infocentre RH, situation au 30 septembre 2026 ; bilan annuel 2025 de l'absentéisme ; projection des départs et de la masse salariale (scénario tendanciel). Données simulées.

Lecture : au 30 septembre 2026, la collectivité compte {nombre(e.effectif)} agents sur emploi permanent, soit {nombre(e.etp)} ETP.

*Effectifs.* La collectivité compte {nombre(e.effectif)} agents sur emploi permanent au 30 septembre 2026, dont {pourcent(e.part_contractuels, 0)} de contractuels. L'âge moyen atteint {nombre(e.age_moyen, 1)} ans et {nombre(e.agents_60_plus)} agents ont 60 ans ou plus. Le taux de vacance des postes est passé de {pourcent(vac0.taux_vacance)} en janvier 2023 à {pourcent(vac1.taux_vacance)} ({nombre(vac1.vacants)} postes), en raison de délais de recrutement allongés depuis 2025.

*Absentéisme.* Le taux d'absentéisme pour raison de santé s'établit à {pourcent(a['taux_absenteisme'])} en 2025, contre {pourcent(ac['taux_absenteisme'])} en 2024. Les arrêts sont moins fréquents ({nombre(a['frequence_pour_100'])} pour 100 agents) mais durent {nombre(a['duree_moyenne_arret'], 1)} jours en moyenne. La maladie ordinaire représente {pourcent(part_mo, 0)} des jours d'absence et les congés de longue maladie ou de longue durée {pourcent(part_longs, 0)}. Le coût direct estimé est de {nombre(a['cout_estime'] / 1e6, 1)} M€, soit {nombre(a['cout_par_agent'])} euros par agent. Au troisième trimestre 2026, le taux remonte à {pourcent(t['taux_absenteisme'])} ({points(t['taux_absenteisme'] - tc['taux_absenteisme'])} par rapport au troisième trimestre 2025). {phrase_directions}

*Territoire.* {pourcent(terr.loc['T6', 'part_plus_45_min'], 0)} des agents résidant dans les Hauts cantons et {pourcent(terr.loc['T5', 'part_plus_45_min'], 0)} de ceux du Biterrois sont à plus de 45 minutes de leur lieu de travail, contre {pourcent(terr.loc['T1', 'part_plus_45_min'], 0)} dans la métropole. Les Hauts cantons comptent {nombre(terr.loc['T6', 'ratio_postes_residents'], 2)} postes par agent résident : les sites y dépendent de recrutements venant d'autres territoires.

*Départs et masse salariale.* Sur la base des taux de départ observés depuis 2024, {nombre(round(p['departs_5_ans'], -1))} agents partiraient à la retraite d'ici septembre 2031 et {nombre(round(p['departs_10_ans'], -1))} d'ici 2036. La catégorie C est la plus exposée ({pourcent(cat5['C'], 0)} de ses agents en cinq ans, soit {nombre(round(dep5c['C'], -1))} départs). Le flux annuel passerait de {nombre(d.iloc[0])} départs à {nombre(d.iloc[-1])} en fin de période.

Graphique : Départs à la retraite attendus par année et par catégorie, scénario tendanciel

![](figures/synthese_departs.png){{width=100%}}

Source : infocentre RH, agents en poste au 30 septembre 2026 ; taux de départ observés entre septembre 2024 et septembre 2026. Données simulées.

Note : chaque année compte les douze mois d'octobre à septembre.

Le coût de l'emploi permanent atteint {nombre(base['masse_2025'] / 1e6, 1)} M€ en 2025. La hausse du taux employeur CNRACL (décret n° 2025-86, +3 points par an de 2025 à 2028) ajoute {nombre(cnracl_2028 / 1e6, 1)} M€ en 2028 par rapport au taux de 2025, davantage que le glissement vieillesse technicité positif cumulé sur la même période ({nombre(gvt_2028 / 1e6, 1)} M€). À effectif constant et sans revalorisation du point, la masse salariale progresserait de {pourcent(hausse_2028)} entre 2025 et 2028. À titre de repère, les frais de personnel représentent {pourcent(c['ofgl_part_mediane'], 0)} des dépenses de fonctionnement d'un département médian en {c['ofgl_annee']} et ont augmenté de {pourcent(c['ofgl_evolution'], 0)} depuis 2019 pour l'ensemble des départements (OFGL).

# Alertes

{alerte_trimestre}

Les départs annuels à la retraite augmenteraient de {pourcent(d.iloc[-1] / d.iloc[0] - 1, 0)} en dix ans, surtout sur des métiers de catégorie C (agents des collèges, des routes) dont les délais de recrutement sont déjà longs.

La hausse des cotisations CNRACL alourdit à elle seule la masse salariale de {pourcent(cnracl_2028 / base["masse_2025"], 1)} d'ici 2028, avant toute mesure nouvelle.

# Recommandations

1. Engager avec la {direction_prioritaire} et le service prévention un plan d'action sur les arrêts longs et les accidents de service, et suivre l'indice comparatif de chaque direction dans le bilan trimestriel.
2. Construire un plan de recrutement et de transmission des savoirs pour les métiers de catégorie C, en priorité dans les collèges et les centres routiers, à partir de la projection des départs par direction et par site.
3. Intégrer la projection de la masse salariale (CNRACL, GVT, taux de remplacement) dans la préparation budgétaire du chapitre 012 dès 2027, avec deux scénarios de taux de remplacement soumis à arbitrage.
4. Étudier pour les agents à plus de 45 minutes de leur site les leviers du télétravail et du rattachement à un site plus proche ; l'étude d'impact jointe chiffre ces options.
5. Réduire le délai de saisie des arrêts ({nombre(c['annuel']['saisie']['mediane'])} jours en médiane, {pourcent(c['annuel']['saisie']['part_tardive'])} au-delà de 15 jours) afin de fiabiliser les chiffres du dernier mois.

# Évolution du système d'aide à la décision

L'infocentre RH repose désormais sur un entrepôt PostgreSQL alimenté chaque mois par l'extraction du SIRH, contrôlé par 18 règles de qualité et transformé par dbt en un modèle en étoile testé (effectifs, absences, rémunérations). Les bilans trimestriels sont produits sans retraitement manuel et les directions accèdent à un tableau de bord limité aux données agrégées. La prochaine étape consiste à brancher l'univers décisionnel existant sur ces tables, à publier le jeu agrégé en open data et à étendre le modèle à la formation et aux recrutements.

Sources : infocentre RH (données simulées), situation au 30 septembre 2026 ; taux de départ observés entre septembre 2024 et septembre 2026 ; Relyens, panorama 2026 ({nombre(100 * REF_RELYENS, 1)} % pour les fonctionnaires CNRACL, non directement comparable) ; OFGL, comptes consolidés des départements. Méthode de projection : application des taux de départ par âge aux agents en poste, coût moyen du remplaçant inférieur de 18 % à celui du partant, GVT positif de 1,2 % par an.
"""
    figures = DOSSIER / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    figure_departs(p, figures / "synthese_departs.png")
    return rendre(contenu, {"title": "Observatoire RH : synthèse au 30 septembre 2026",
                            "destinataire": "Directeur général des services ; directrice générale adjointe ressources humaines",
                            "objet": "Constats, alertes et recommandations de l'observatoire RH",
                            "date_note": date_longue(date.today()), "reference": "SED-SYN-2026"},
                  DOSSIER / "synthese_direction.pdf")


if __name__ == "__main__":
    print(ecrire())
