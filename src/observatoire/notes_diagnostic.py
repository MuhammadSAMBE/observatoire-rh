"""Note de diagnostic organisationnel : effectifs, encadrement, vacance, âges, par direction et par site."""

from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from observatoire.charte import GRIS, GRIS_CLAIR, PRUNE, VERT_EAU, appliquer_style, nombre, pourcent
from observatoire.config import LIVRABLES
from observatoire.exports import diagnostic_organisationnel
from observatoire.notes_bilans import date_longue
from observatoire.notes_rendu import rendre

DOSSIER = LIVRABLES / "notes"


def court(nom: str) -> str:
    for prefixe in ("Direction de l'", "Direction de la ", "Direction des ", "Direction du ", "Direction de "):
        if nom.startswith(prefixe):
            nom = nom[len(prefixe):]
            break
    return "Direction générale" if nom == "Direction générale des services" else nom[0].upper() + nom[1:]


def figure_pyramide(pyramide: pd.DataFrame, chemin: Path) -> None:
    appliquer_style()
    p = pyramide.assign(tranche=(pyramide.age.clip(20, 65) // 5) * 5).groupby(["tranche", "sexe"]).agents.sum().unstack(fill_value=0)
    libelles = [f"{t} à {t + 4} ans" if t < 65 else "65 ans et plus" for t in p.index]
    fig, ax = plt.subplots(figsize=(3.5, 3.1))
    y = np.arange(len(p))
    ax.barh(y, -p.get("M", 0), color=PRUNE, height=0.75, label="Hommes")
    ax.barh(y, p.get("F", 0), color=VERT_EAU, height=0.75, label="Femmes")
    ax.set_yticks(y, libelles, fontsize=7.5)
    ax.xaxis.set_major_formatter(lambda v, _: nombre(abs(v)))
    ax.tick_params(axis="x", labelsize=7.5)
    ax.axvline(0, color=GRIS, lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.legend(fontsize=7.5, loc="lower right")
    fig.savefig(chemin)
    plt.close(fig)


def figure_vacance(d: pd.DataFrame, chemin: Path) -> None:
    appliquer_style()
    d = d.sort_values("taux_vacance")
    fig, ax = plt.subplots(figsize=(3.7, 3.1))
    y = np.arange(len(d))
    ax.hlines(y, 100 * d.taux_rotation_12_mois, 100 * d.taux_vacance, color=GRIS_CLAIR, lw=2)
    ax.scatter(100 * d.taux_vacance, y, color=PRUNE, s=22, zorder=3, label="Taux de vacance")
    ax.scatter(100 * d.taux_rotation_12_mois, y, color=VERT_EAU, edgecolor=GRIS, linewidth=0.4, s=24, zorder=3,
               label="Sorties sur 12 mois")
    ax.set_yticks(y, [court(n) for n in d.direction], fontsize=7.2)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax.tick_params(axis="x", labelsize=7.5)
    ax.grid(axis="y", visible=False)
    ax.legend(fontsize=7, loc="lower right")
    fig.savefig(chemin)
    plt.close(fig)


def ecrire() -> Path:
    data = diagnostic_organisationnel()
    d, s, pyr = data["direction"], data["site"], data["pyramide"]
    figures = DOSSIER / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    figure_pyramide(pyr, figures / "diagnostic_pyramide.png")
    figure_vacance(d, figures / "diagnostic_vacance.png")

    eff = d.effectif.sum()
    encadrants = (d.taux_encadrement * d.effectif).sum()
    vacants, ouverts = d.postes_vacants.sum(), d.postes_ouverts.sum()
    plus_60 = d.agents_60_ans_plus.sum()
    age_moyen = (d.age_moyen * d.effectif).sum() / eff
    deux_grandes = d.nlargest(2, "effectif")
    vac_max = d.nlargest(3, "taux_vacance")
    age_max = d.nlargest(2, "part_55_ans_plus")
    enc = d.assign(agents_par_encadrant=1 / d.taux_encadrement)
    enc_large, enc_serre = enc.nlargest(1, "agents_par_encadrant").iloc[0], enc.nsmallest(1, "agents_par_encadrant").iloc[0]
    sites_publies = s[s.secret_statistique == "non"].assign(effectif=lambda x: pd.to_numeric(x.effectif))
    par_type = sites_publies.groupby("type_site").agg(sites=("site", "count"), mediane=("effectif", "median"),
                                                      total=("effectif", "sum")).sort_values("total", ascending=False)
    colleges = par_type.loc["Collège"]
    masques = s[s.secret_statistique == "oui"].type_site.str.lower().value_counts()
    phrase_masques = " ; ".join(f"{nombre(n)} {t}{'s' if n > 1 else ''}" for t, n in masques.items())

    tableau = ["| Direction | Agents | ETP | Agents par encadrant | Postes vacants | Taux de vacance | 55 ans et plus |",
               "|------------------------------|---------:|---------:|----------:|----------:|----------:|----------:|"]
    for r in d.sort_values("effectif", ascending=False).itertuples():
        tableau.append(f"| {court(r.direction)} | {nombre(r.effectif)} | {nombre(r.etp)} | {nombre(1 / r.taux_encadrement, 1)} | "
                       f"{nombre(r.postes_vacants)} | {pourcent(r.taux_vacance)} | {pourcent(r.part_55_ans_plus, 0)} |")
    tableau.append(f"| Ensemble | {nombre(eff)} | {nombre(d.etp.sum())} | {nombre(eff / encadrants, 1)} | "
                   f"{nombre(vacants)} | {pourcent(vacants / ouverts)} | {pourcent((d.part_55_ans_plus * d.effectif).sum() / eff, 0)} |")
    types = "\n".join(f"| {t} | {nombre(r.sites)} | {nombre(r.total)} | {nombre(r.mediane)} |" for t, r in par_type.iterrows())

    contenu = f"""
# Effectifs et structure

Au 30 septembre 2026, la collectivité compte {nombre(eff)} agents sur emploi permanent pour {nombre(d.etp.sum())} ETP. Deux directions réunissent {pourcent(deux_grandes.effectif.sum() / eff, 0)} des effectifs : {court(deux_grandes.iloc[0].direction).lower()} ({nombre(deux_grandes.iloc[0].effectif)} agents, surtout dans les collèges) et {court(deux_grandes.iloc[1].direction).lower()} ({nombre(deux_grandes.iloc[1].effectif)}). La collectivité compte {nombre(encadrants)} encadrants, soit un encadrant pour {nombre(eff / encadrants, 1)} agents. Le ratio va d'un encadrant pour {nombre(enc_serre.agents_par_encadrant, 1)} agents ({court(enc_serre.direction).lower()}) à un pour {nombre(enc_large.agents_par_encadrant, 0)} ({court(enc_large.direction).lower()}) ; il dépend de la définition des postes d'encadrement dans le SIRH et doit être lu avec les directions avant toute conclusion.

Tableau : Effectifs, encadrement et vacance par direction, au 30 septembre 2026

{chr(10).join(tableau)}

Source : infocentre RH, agents sur emploi permanent et postes budgétaires au 30 septembre 2026. Données simulées.

Lecture : la {deux_grandes.iloc[0].direction[0].lower()}{deux_grandes.iloc[0].direction[1:]} compte {nombre(deux_grandes.iloc[0].effectif)} agents sur emploi permanent.

# Âges et vacance

```{{=typst}}
#grid(columns: (1fr, 1fr), gutter: 12pt,
  [#legende("graphique")[Pyramide des âges, emploi permanent] #image("figures/diagnostic_pyramide.png", width: 100%)],
  [#legende("graphique")[Taux de vacance et sorties sur 12 mois, par direction] #image("figures/diagnostic_vacance.png", width: 100%)])
```

Source : infocentre RH, situation au 30 septembre 2026. Données simulées.

L'âge moyen atteint {nombre(age_moyen, 1)} ans et {nombre(plus_60)} agents ont 60 ans ou plus. Les directions les plus âgées sont {court(age_max.iloc[0].direction).lower()} et {court(age_max.iloc[1].direction).lower()}, avec respectivement {pourcent(age_max.iloc[0].part_55_ans_plus, 0)} et {pourcent(age_max.iloc[1].part_55_ans_plus, 0)} d'agents de 55 ans et plus.

{nombre(vacants)} postes sur {nombre(ouverts)} sont vacants ({pourcent(vacants / ouverts)}). La vacance est la plus forte {', '.join(f'en {court(r.direction).lower()} ({pourcent(r.taux_vacance)})' for r in vac_max.itertuples())}. Une vacance élevée associée à des sorties nombreuses signale une difficulté de fidélisation ; une vacance élevée avec peu de sorties renvoie plutôt aux délais de recrutement ou à une régulation budgétaire.

# Implantation

Tableau : Sites et agents par type de site, au 30 septembre 2026

| Type de site | Sites | Agents | Effectif médian |
|------------------------------|----------:|----------:|----------:|
{types}

Source : infocentre RH, agents sur emploi permanent par site d'affectation. Données simulées.

Note : sites de moins de 5 agents non détaillés (secret statistique).

Les collèges détaillés ({nombre(colleges.sites)}) emploient {nombre(colleges.total)} agents, avec une médiane de {nombre(colleges.mediane)} agents par établissement : des équipes petites et dispersées, où une absence pèse lourd. Les sites de moins de 5 agents ne sont pas détaillés ({phrase_masques}).

Périmètre : agents sur emploi permanent en poste au 30 septembre 2026. Taux de vacance : postes budgétaires ouverts non pourvus. Sorties sur 12 mois : départs définitifs (retraite, mutation, démission, fin de contrat, disponibilité) rapportés à l'effectif. Données simulées. Détail par site dans le classeur diagnostic_organisationnel.xlsx.
"""
    return rendre(contenu, {"title": "Diagnostic organisationnel au 30 septembre 2026",
                            "destinataire": "Directrice générale adjointe ressources humaines",
                            "objet": "Effectifs, encadrement, vacance et âges par direction et par site",
                            "date_note": date_longue(date.today()), "reference": "SED-ORG-2026-03"},
                  DOSSIER / "note_diagnostic_organisationnel.pdf")


if __name__ == "__main__":
    print(ecrire())
