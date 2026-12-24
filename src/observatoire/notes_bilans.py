"""Notes de commentaire de deux pages accompagnant chaque bilan d'absentéisme."""

import json
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from matplotlib.patches import Patch

from observatoire.charte import FOND, GRIS_FONCE, PRUNE, VERT_EAU, appliquer_style, nombre, pourcent
from observatoire.config import LIVRABLES, parametres
from observatoire.notes_rendu import rendre

DOSSIER = LIVRABLES / "notes"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
ORDINAUX = {1: "premier", 2: "deuxième", 3: "troisième", 4: "quatrième"}
REF_RELYENS = 0.098


def date_longue(d: date) -> str:
    return f"{d.day} {MOIS[d.month - 1]} {d.year}"


def points(x: float) -> str:
    signe = "+" if x > 0 else ""
    return f"{signe}{nombre(100 * x, 1)} point{'s' if abs(100 * x) >= 2 else ''}"


def tendance(delta: float, seuil: float) -> str:
    if abs(delta) < seuil:
        return "stable"
    return "en hausse" if delta > 0 else "en baisse"


def libelle_periode(resume: dict) -> tuple[str, str]:
    if resume["type"] == "annuel":
        return f"en {resume['periode']}", f"en {resume['comparaison']}"
    t, a = resume["periode"].split()
    tc, ac = resume["comparaison"].split()
    return f"au {ORDINAUX[int(t[1])]} trimestre {a}", f"au {ORDINAUX[int(tc[1])]} trimestre {ac}"


# Figures

def figure_evolution(resume: dict, chemin: Path) -> None:
    appliquer_style()
    serie = pd.DataFrame(resume["serie"])
    serie["mois"] = pd.to_datetime(serie["mois"])
    fig, ax = plt.subplots(figsize=(7.2, 2.3))
    debut = pd.Timestamp(resume["periode_debut"])
    ax.axvspan(debut, serie.mois.max() + pd.offsets.MonthEnd(0), color=FOND, lw=0, label="période du bilan")
    ax.plot(serie.mois, 100 * serie.taux_absenteisme, color=PRUNE, lw=1.8, label="Raison de santé")
    ax.plot(serie.mois, 100 * serie.taux_maladie_ordinaire, color=VERT_EAU, lw=2.2, label="dont maladie ordinaire")
    ax.set_ylim(0, max(11, 100 * serie.taux_absenteisme.max() + 1))
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax.legend(loc="lower left", ncol=3)
    # graduations trimestrielles en français
    graduations = pd.date_range(serie.mois.min(), serie.mois.max(), freq="3MS")
    ax.set_xticks(graduations, [f"{MOIS_COURTS[d.month - 1]} {d.year}" for d in graduations], fontsize=7.5)
    fig.savefig(chemin)
    plt.close(fig)


def figure_directions(resume: dict, chemin: Path, etroit: bool = False) -> None:
    """Taux par direction ; `etroit` : version en hauteur pour les petits écrans du site."""
    appliquer_style()
    d = pd.DataFrame(resume["axes"]["direction"]).sort_values("taux_absenteisme")
    d["libelle"] = d.modalite.str.replace("Direction de l'", "", regex=False).str.replace("Direction de la ", "", regex=False) \
        .str.replace("Direction des ", "", regex=False).str.replace("Direction du ", "", regex=False) \
        .str.replace("Direction générale des services", "Direction générale", regex=False).str.capitalize()
    moyenne = resume["indicateurs"]["taux_absenteisme"]
    fig, ax = plt.subplots(figsize=(3.6, 5.4) if etroit else (7.2, 3.3))
    couleurs = [PRUNE if t > moyenne * 1.1 else VERT_EAU for t in d.taux_absenteisme]
    ax.barh(d.libelle, 100 * d.taux_absenteisme, color=couleurs, height=0.65)
    ax.axvline(100 * moyenne, color=GRIS_FONCE, lw=0.9, ls=(0, (3, 2)))
    ax.text(100 * moyenne, len(d) - 0.4, f" moyenne {nombre(100 * moyenne, 1)} %", fontsize=8, color=GRIS_FONCE, va="bottom")
    for y, t in enumerate(d.taux_absenteisme):
        ax.text(100 * t + 0.12, y, nombre(100 * t, 1), va="center", fontsize=7.5)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x")
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax.tick_params(axis="y", labelsize=8)
    ax.legend(handles=[Patch(color=PRUNE, label="plus de 10 % au-dessus de la moyenne"),
                       Patch(color=VERT_EAU, label="autres directions")], loc="upper left", bbox_to_anchor=(-0.5 if etroit else 0, -0.05 if etroit else -0.09),
              ncol=1 if etroit else 2, fontsize=7.5)
    fig.savefig(chemin)
    plt.close(fig)


# Commentaire

def article(nom: str) -> str:
    """« Direction de l'insertion » devient « la direction de l'insertion »."""
    return "la " + nom[0].lower() + nom[1:]


def directions_commentaire(directions: list[dict], moyenne: float) -> str:
    haut = [d for d in directions if d["taux_absenteisme"] > moyenne * 1.1]
    texte = ""
    if haut:
        noms = [f"{article(d['modalite'])} ({pourcent(d['taux_absenteisme'])})" for d in haut[:4]]
        en_lettres = {1: "Une", 2: "Deux", 3: "Trois", 4: "Quatre", 5: "Cinq", 6: "Six"}.get(len(haut), str(len(haut)))
        texte += f"{en_lettres} direction{'s' if len(haut) > 1 else ''} dépasse{'nt' if len(haut) > 1 else ''} la moyenne de plus de 10 % : " \
                 + ", ".join(noms) + ". "
    structure = [d for d in haut if d["indice_comparatif"] < 1.08]
    propre = sorted([d for d in directions if d["indice_comparatif"] >= 1.10 and d["effectif_moyen"] >= 150],
                    key=lambda d: -d["indice_comparatif"])
    if structure:
        texte += ("Pour " + ", ".join(article(d["modalite"]) for d in structure) +
                  ", l'écart tient surtout à la structure des effectifs : une fois corrigé du poids de la catégorie C, "
                  "l'indice comparatif est proche de 1 (" + ", ".join(nombre(d["indice_comparatif"], 2) for d in structure) + "). ")
    if propre:
        texte += ("À structure égale, l'écart le plus net concerne " + " et ".join(
            f"{article(d['modalite'])} (indice {nombre(d['indice_comparatif'], 2)})" for d in propre[:2]) +
                  " : il ne s'explique pas par la catégorie et justifie un examen plus fin, site par site. ")
    petits = [d for d in haut if d["effectif_moyen"] < 150]
    if petits:
        texte += ("Le taux de " + ", ".join(article(d["modalite"]) for d in petits) +
                  f" repose sur un effectif d'environ {nombre(petits[0]['effectif_moyen'])} agents : quelques congés longs suffisent à le faire varier.")
    return texte


def commentaire(resume: dict) -> dict:
    i, c = resume["indicateurs"], resume["indicateurs_comparaison"]
    quand, quand_c = libelle_periode(resume)
    d_taux = i["taux_absenteisme"] - c["taux_absenteisme"]
    d_freq = i["frequence_pour_100"] - c["frequence_pour_100"]
    d_duree = i["duree_moyenne_arret"] - c["duree_moyenne_arret"]
    cat = {r["modalite"]: r for r in resume["axes"]["categorie"]}
    directions = sorted(resume["axes"]["direction"], key=lambda r: -r["taux_absenteisme"])
    ages = {r["modalite"]: r for r in resume["axes"]["tranche_age"]}
    motifs = {r["modalite"]: r for r in resume["motifs"]}
    motifs_c = {r["modalite"]: r for r in resume["motifs_comparaison"]}
    mo = motifs["Maladie ordinaire"]
    longs = motifs["Longue maladie, longue durée, grave maladie"]

    essentiel = (f"Le taux d'absentéisme pour raison de santé s'établit à {pourcent(i['taux_absenteisme'])} {quand}, "
                 f"contre {pourcent(c['taux_absenteisme'])} {quand_c} ({points(d_taux)}). ")
    if d_freq < 0 and d_duree > 0:
        essentiel += (f"Les arrêts sont moins nombreux ({nombre(i['frequence_pour_100'], 1)} pour 100 agents contre "
                      f"{nombre(c['frequence_pour_100'], 1)}) mais plus longs : leur durée moyenne passe de "
                      f"{nombre(c['duree_moyenne_arret'], 1)} à {nombre(i['duree_moyenne_arret'], 1)} jours. "
                      "Le poids des arrêts longs dans les jours perdus augmente.")
    elif d_freq > 0 and d_duree > 0:
        essentiel += "Fréquence et durée des arrêts progressent ensemble, ce qui appelle une vigilance particulière."
    else:
        essentiel += (f"La fréquence des arrêts est {tendance(d_freq / max(c['frequence_pour_100'], 1), 0.03)} "
                      f"({nombre(i['frequence_pour_100'], 1)} pour 100 agents) et leur durée moyenne "
                      f"{tendance(d_duree / max(c['duree_moyenne_arret'], 1), 0.03)} ({nombre(i['duree_moyenne_arret'], 1)} jours).")

    ecart_c_a = cat["C"]["taux_absenteisme"] / cat["A"]["taux_absenteisme"]
    population = (f"L'écart entre catégories reste marqué : {pourcent(cat['C']['taux_absenteisme'])} pour les agents de catégorie C, "
                  f"{pourcent(cat['B']['taux_absenteisme'])} en catégorie B et {pourcent(cat['A']['taux_absenteisme'])} en catégorie A, "
                  f"soit un rapport de {nombre(ecart_c_a, 1)} entre C et A. ")
    jeunes, seniors = ages.get("30 à 39 ans"), ages.get("60 ans et plus")
    if jeunes and seniors:
        population += (f"Le taux croît avec l'âge, de {pourcent(jeunes['taux_absenteisme'])} chez les 30 à 39 ans à "
                       f"{pourcent(seniors['taux_absenteisme'])} chez les 60 ans et plus, sous l'effet des congés longs. ")
    population += (f"La part des agents arrêtés au moins une fois (taux d'exposition) atteint {pourcent(i['taux_exposition'], 0)}.")

    texte_directions = directions_commentaire(directions, i["taux_absenteisme"])

    texte_motifs = (f"La maladie ordinaire représente {pourcent(mo['part_jours'], 0)} des jours d'absence et les congés de longue maladie, "
                    f"de longue durée et de grave maladie {pourcent(longs['part_jours'], 0)}, pour seulement "
                    f"{nombre(longs['arrets'])} arrêts débutés sur la période. ")
    texte_motifs += (f"Les arrêts courts (7 jours ou moins) forment {pourcent(i['part_arrets_courts_mo'], 0)} des arrêts de maladie ordinaire, "
                     f"contre {pourcent(c['part_arrets_courts_mo'], 0)} {quand_c}. ")
    if c["part_arrets_courts_mo"] - i["part_arrets_courts_mo"] > 0.02:
        texte_motifs += ("Ce recul coïncide avec la baisse de l'indemnisation des congés de maladie ordinaire à 90 % "
                         "depuis le 1er mars 2025, qui pèse surtout sur les arrêts courts ; les données simulées ne permettent "
                         "pas d'en isoler l'effet. ")
    texte_motifs += (f"Pour les accidents de service, le taux de gravité est de {nombre(i['taux_gravite_at'], 2)} jour pour 1 000 heures "
                     f"travaillées ({nombre(c['taux_gravite_at'], 2)} {quand_c}).")

    cout = (f"Le coût direct estimé des absences pour raison de santé atteint {nombre(i['cout_estime'] / 1e6, 1)} millions d'euros "
            f"{quand}, soit {nombre(i['cout_par_agent'])} euros par agent. Il s'agit de la rémunération maintenue pendant les absences, "
            "charges comprises, sans le coût des remplacements ni les coûts indirects.")
    if resume["type"] == "annuel":
        cout += (f" À titre de repère, Relyens estime à 2 455 euros par agent le coût moyen des absences en 2025 dans la fonction publique "
                 f"territoriale ; le périmètre n'est pas identique.")

    vigilance = []
    s = resume["saisie"]
    vigilance.append(f"Le délai médian de saisie des arrêts est de {nombre(s['mediane'])} jours et {pourcent(s['part_tardive'])} des arrêts "
                     "ont été saisis plus de 15 jours après leur début : les chiffres du dernier mois restent provisoires.")
    if resume["type"] == "annuel":
        vigilance.append(f"Le taux de la collectivité ({pourcent(i['taux_absenteisme'])}) reste inférieur au taux national publié par Relyens "
                         f"pour 2025 ({pourcent(REF_RELYENS)}), mais cette référence porte sur les seuls fonctionnaires affiliés à la CNRACL.")
    else:
        vigilance.append("Un trimestre d'été se compare uniquement au même trimestre de l'année précédente : la saisonnalité des arrêts "
                         "(pic hivernal, creux d'août) interdit la comparaison avec le trimestre précédent.")
    vigilance.append(f"Les jours d'absence de la maternité et de la paternité ({pourcent(i['taux_global_avec_parentalite'] - i['taux_absenteisme'])} "
                     "des jours de présence) sont suivis à part et ne relèvent pas d'une politique de prévention.")
    return {"essentiel": essentiel, "population": population, "directions": texte_directions,
            "motifs": texte_motifs, "cout": cout, "vigilance": vigilance}


def ecrire_note(resume: dict) -> Path:
    nom = f"note_bilan_absenteisme_{resume['periode'].replace(' ', '_')}"
    figures = DOSSIER / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    figure_evolution(resume, figures / f"{nom}_evolution.png")
    figure_directions(resume, figures / f"{nom}_directions.png")
    t = commentaire(resume)
    i, c = resume["indicateurs"], resume["indicateurs_comparaison"]
    quand, quand_c = libelle_periode(resume)

    vigilance = "\n\n".join(t["vigilance"])
    source = (f"Source : infocentre RH, bilan {resume['type']} de l'absentéisme {resume['periode']} "
              f"(classeur bilan_absenteisme_{resume['periode'].replace(' ', '_')}.xlsx). Données simulées.")
    contenu = f"""
# L'essentiel

{t['essentiel']}

Tableau : Chiffres clés de l'absentéisme, {resume['periode']}

| Indicateur | Valeur | Comparaison |
|------------------------------------------|--------------:|------------------------------|
| Taux d'absentéisme pour raison de santé | {pourcent(i["taux_absenteisme"])} | {points(i['taux_absenteisme'] - c['taux_absenteisme'])} sur un an |
| Arrêts pour 100 agents | {nombre(i["frequence_pour_100"], 1)} | {resume['comparaison']} : {nombre(c['frequence_pour_100'], 1)} |
| Durée moyenne d'un arrêt | {nombre(i['duree_moyenne_arret'], 1)} j | {resume['comparaison']} : {nombre(c['duree_moyenne_arret'], 1)} j |
| Coût direct estimé | {nombre(i['cout_estime'] / 1e6, 1)} M€ | {nombre(i['cout_par_agent'])} euros par agent |

{source}

Lecture : {quand}, le taux d'absentéisme pour raison de santé est de {pourcent(i["taux_absenteisme"])}, soit {points(i['taux_absenteisme'] - c['taux_absenteisme'])} par rapport à {resume['comparaison']}.

Graphique : Taux d'absentéisme mensuel pour raison de santé, en %

![](figures/{nom}_evolution.png){{width=100%}}

{source}

Note : la période couverte par le bilan est grisée.

# Populations

{t['population']}

# Directions

{t['directions']}

Graphique : Taux d'absentéisme pour raison de santé par direction, {resume['periode']}

![](figures/{nom}_directions.png){{width=100%}}

{source}

Note : l'indice comparatif est le taux observé rapporté au taux qu'aurait la direction si chacune de ses catégories avait le taux de la collectivité. Le détail figure dans l'onglet « Par direction » du classeur.

# Motifs et durées

{t['motifs']}

# Coût

{t['cout']}

# Points de vigilance

{vigilance}

Périmètre : agents sur emploi permanent, effectif moyen de {nombre(i['effectif_moyen'])} agents. Taux : jours calendaires d'absence pour raison de santé (hors maternité et paternité) rapportés aux jours de présence. Définitions complètes dans l'onglet Méthodologie du classeur et dans docs/indicateurs.md. Données simulées.
"""
    titre = f"Bilan {resume['type']} de l'absentéisme, {resume['periode']}"
    return rendre(contenu, {"title": titre, "destinataire": "Directrice des ressources humaines",
                            "objet": "Note de commentaire du bilan",
                            "date_note": date_longue(date.today()), "reference": f"SED-ABS-{resume['periode'].replace(' ', '')}"},
                  DOSSIER / f"{nom}.pdf")


def produire_tout() -> list[Path]:
    from observatoire.indicateurs import Periode
    p = parametres()["bilans"]
    sorties = []
    for libelle, periode in [(f"T{p['trimestriel'][-1]}_{p['trimestriel'][:4]}", Periode.trimestre(p["trimestriel"])),
                             (str(p["annuel"]), Periode.annee(p["annuel"]))]:
        resume = json.loads((LIVRABLES / "bilans" / f"bilan_absenteisme_{libelle}.json").read_text(encoding="utf-8"))
        resume["periode_debut"] = str(periode.debut)
        sorties.append(ecrire_note(resume))
    return sorties


if __name__ == "__main__":
    for chemin in produire_tout():
        print(chemin)
