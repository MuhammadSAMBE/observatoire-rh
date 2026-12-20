"""Rapport de contrôle qualité de l'extraction SIRH (page HTML) et classeur des anomalies."""

from pathlib import Path

import pandas as pd
from jinja2 import Template

from observatoire.charte import COLLECTIVITE, CSS, SERVICE, nombre
from observatoire.excel import Classeur

GABARIT = Template("""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Rapport de contrôle qualité</title><style>{{ css }}</style></head>
<body><main>
<p class="entete">{{ collectivite }}, {{ service }}</p>
<h1>Rapport de contrôle qualité de l'extraction SIRH</h1>
<p class="chapeau">Contrôle du {{ date }}. Extraction simulée, pseudonymisée avant contrôle.</p>
<p>Le contrôle a détecté {{ total }} anomalies. {{ bloquantes }} lignes ont été écartées de l'infocentre (anomalies
bloquantes) et {{ avertissements }} avertissements ont été transmis aux gestionnaires.</p>
<p>Une anomalie bloquante écarte la ligne concernée de l'infocentre : le modèle de staging dbt fait une anti-jointure
sur la table <code>qualite.anomalies</code>. Les avertissements ne sont pas exclus ; ils sont signalés au service gestionnaire
pour correction dans le SIRH à la source.</p>
<h2>1. Synthèse par règle</h2>
<p class="titre-tableau">Tableau 1 : Résultat des contrôles par règle</p>
<table><tr><th>Règle</th><th>Table</th><th>Contrôle</th><th>Gravité</th><th class="n">Lignes contrôlées</th><th class="n">Anomalies</th><th class="n">Pour mille</th></tr>
{% for r in synthese %}<tr><td>{{ r.regle }}</td><td>{{ r.table_source }}</td><td>{{ r.libelle }}</td>
<td class="{{ r.gravite }}">{{ r.gravite }}</td><td class="n">{{ r.lignes }}</td><td class="n">{{ r.anomalies }}</td><td class="n">{{ r.taux }}</td></tr>
{% endfor %}</table>
<p class="source">Source : extraction SIRH simulée, contrôles de <code>observatoire.qualite</code>.</p>
<p class="source">Lecture : la règle {{ premiere.regle }} a contrôlé {{ premiere.lignes }} lignes de la table {{ premiere.table_source }}
et relevé {{ premiere.anomalies }} anomalies, soit {{ premiere.taux }} pour mille.</p>
<h2>2. Détail des anomalies bloquantes</h2>
<p class="titre-tableau">Tableau 2 : Les 60 premières anomalies bloquantes</p>
<table><tr><th>Table</th><th class="n">Ligne</th><th>Règle</th><th>Détail</th></tr>
{% for a in detail %}<tr><td>{{ a.table_source }}</td><td class="n">{{ a.ligne }}</td><td>{{ a.regle }}</td><td>{{ a.detail }}</td></tr>
{% endfor %}</table>
<p class="source">Source : table <code>qualite.anomalies</code>. La liste complète est fournie dans le fichier
<code>anomalies.xlsx</code> et dans la table <code>qualite.anomalies</code>.</p>
<p class="source">Lecture : chaque ligne désigne une ligne de l'extraction écartée de l'infocentre et la règle qu'elle enfreint.</p>
</main></body></html>""")

SOURCE = "extraction SIRH simulée et pseudonymisée, contrôles de observatoire.qualite (table qualite.anomalies)."


def _classeur(anomalies: pd.DataFrame, synthese: pd.DataFrame, date_controle: str, chemin: Path) -> None:
    cl = Classeur("Contrôle qualité de l'extraction SIRH")
    f = cl.feuille("Synthèse", f"Contrôle du {date_controle}. Extraction simulée, pseudonymisée avant contrôle.")
    premiere = synthese.iloc[0]
    f.tableau("Résultat des contrôles par règle",
              ["Règle", "Table", "Contrôle", "Gravité", "Lignes contrôlées", "Anomalies", "Pour mille"],
              synthese[["regle", "table_source", "libelle", "gravite", "lignes_controlees", "anomalies",
                        "taux_pour_mille"]].values.tolist(),
              [None, None, None, None, "#,##0", "#,##0", "0.00"], SOURCE,
              note="une anomalie bloquante écarte la ligne de l'infocentre ; un avertissement est transmis au service gestionnaire.",
              lecture=f"la règle {premiere.regle} a contrôlé {nombre(premiere.lignes_controlees)} lignes de la table "
                      f"{premiere.table_source} et relevé {nombre(premiere.anomalies)} anomalies.",
              largeurs=[8, 16, 62, 14, 14, 12, 12])
    f = cl.feuille("Anomalies", "Liste complète des anomalies détectées")
    colonnes = ["table_source", "ligne", "cle", "regle", "libelle", "gravite", "detail", "date_controle"]
    f.tableau("Anomalies détectées, une ligne par anomalie",
              ["Table", "Ligne", "Clé", "Règle", "Contrôle", "Gravité", "Détail", "Date du contrôle"],
              anomalies[colonnes].astype(object).where(anomalies[colonnes].notna(), None).values.tolist(),
              [None, "0", None, None, None, None, None, None], SOURCE,
              lecture="chaque ligne désigne une ligne de l'extraction et la règle qu'elle enfreint.",
              largeurs=[16, 9, 14, 8, 52, 14, 40, 14])
    cl.enregistrer(chemin)


def ecrire_rapport(anomalies: pd.DataFrame, synthese: pd.DataFrame, dossier: Path) -> None:
    dossier.mkdir(parents=True, exist_ok=True)
    lignes = [{"regle": r.regle, "table_source": r.table_source, "libelle": r.libelle, "gravite": r.gravite,
               "lignes": nombre(r.lignes_controlees) if pd.notna(r.lignes_controlees) else "",
               "anomalies": r.anomalies, "taux": "" if pd.isna(r.taux_pour_mille) else nombre(r.taux_pour_mille, 2)}
              for r in synthese.itertuples()]
    date_controle = pd.Timestamp(anomalies.date_controle.iloc[0]) if "date_controle" in anomalies and len(anomalies) \
        else pd.Timestamp.today()
    html = GABARIT.render(css=CSS, collectivite=COLLECTIVITE, service=SERVICE, date=date_controle.strftime("%d/%m/%Y"),
                          synthese=lignes, premiere=lignes[0], total=nombre(len(anomalies)),
                          bloquantes=nombre(anomalies[anomalies.gravite == "bloquante"][["table_source", "ligne"]].drop_duplicates().shape[0]),
                          avertissements=nombre((anomalies.gravite == "avertissement").sum()),
                          detail=anomalies[anomalies.gravite == "bloquante"].head(60).to_dict("records"))
    (dossier / "rapport_qualite.html").write_text(html, encoding="utf-8")
    _classeur(anomalies, synthese, date_controle.strftime("%d/%m/%Y"), dossier / "anomalies.xlsx")


if __name__ == "__main__":
    # réécrit le rapport et le classeur à partir des tables qualite chargées par le pipeline, sans relancer les contrôles
    from observatoire.base import lire
    from observatoire.config import LIVRABLES

    anomalies = lire("select * from qualite.anomalies")
    synthese = lire("select * from qualite.synthese_controles")
    ecrire_rapport(anomalies, synthese, LIVRABLES / "qualite")
