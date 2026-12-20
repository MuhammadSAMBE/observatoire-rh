"""Rendu PDF des documents rédigés en Markdown (cadrage, veille, note RGPD, guide de passation)."""

from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from observatoire.config import LIVRABLES, RACINE
from observatoire.excel import Classeur
from observatoire.notes_bilans import date_longue
from observatoire.notes_rendu import rendre

DOCUMENTS = {
    "cadrage/note_cadrage.md": "cadrage/note_cadrage.pdf",
    "cadrage/fiche_demande_etude.md": "cadrage/fiche_demande_etude.pdf",
    "veille/veille_absenteisme.md": "notes/veille_absenteisme.pdf",
    "confidentialite/note_rgpd.md": "notes/note_rgpd.pdf",
    "passation/guide_passation.md": "notes/guide_passation.pdf",
}


def lire_source(chemin: Path) -> tuple[dict, str]:
    texte = chemin.read_text(encoding="utf-8")
    _, entete, corps = texte.split("---\n", 2)
    return yaml.safe_load(entete), corps


def jalons() -> Path:
    """Tableau de suivi des jalons : l'écart est une formule, pour que le classeur reste à jour à la saisie."""
    t = pd.read_csv(RACINE / "cadrage" / "jalons.csv", dtype=str).fillna("")
    cl = Classeur("Suivi des jalons de l'observatoire RH, phase 1 (mise en situation)")
    f = cl.feuille("Jalons", "Dates prévues et réalisées ; l'écart et l'état se calculent à la saisie de la date réalisée")
    lignes = []
    premiere = f.ligne + 2  # ligne du titre du tableau, puis en-tête
    for i, r in enumerate(t.itertuples(), premiere):
        lignes.append([r.jalon, r.libelle, date.fromisoformat(r.prevu), date.fromisoformat(r.realise) if r.realise else None,
                       f'=IF(E{i}="","",E{i}-D{i})', f'=IF(E{i}="","À venir",IF(F{i}>0,"En retard","Dans les délais"))',
                       r.cause_ecart])
    f.tableau("Jalons de la phase 1", ["Jalon", "Libellé", "Date prévue", "Date réalisée", "Écart (jours calendaires)", "État",
                                       "Cause de l'écart"], lignes,
              [None, None, "dd/mm/yyyy", "dd/mm/yyyy", "+0;-0;0", "General", None],
              "Département fictif, service Études et Données ; planning de la note de cadrage (cadrage/planning.md).",
              lecture="un écart positif signale un jalon atteint après la date prévue.",
              largeurs=[7, 46, 13, 13, 14, 15, 60])
    chemin = RACINE / "cadrage" / "jalons.xlsx"
    cl.enregistrer(chemin)
    return chemin


def produire_tout() -> list[Path]:
    sorties = [jalons()]
    for source, cible in DOCUMENTS.items():
        chemin = RACINE / source
        if not chemin.exists():
            continue
        entete, corps = lire_source(chemin)
        entete.setdefault("date_note", date_longue(date.today()))
        sorties.append(rendre(corps, entete, LIVRABLES / cible))
    return sorties


if __name__ == "__main__":
    for c in produire_tout():
        print(c)
