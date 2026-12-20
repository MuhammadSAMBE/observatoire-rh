"""Contrôle de la rédaction : ponctuation, symboles, vocabulaire et typographie des fichiers suivis et des livrables."""

import re
import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook

RACINE = Path(__file__).resolve().parent.parent

TIRETS = re.compile("[\u2013\u2014]")
SYMBOLES = re.compile("[\u2190-\u21ff\u2600-\u27bf\u2b00-\u2bff\U0001f000-\U0001faff\u2705\u2714\u2716\u2728\u2b50]")
FORMULES = [
    "plonger dans", "il est important de noter", "en conclusion", "dans un monde où", "n'hésitez pas", "véritable levier",
    "au cœur de", "booster", "révolutionner", "incontournable", "robuste et scalable", "clé en main", "explorer",
    "naviguer", "incroyable", "puissant", "parfait", "exceptionnel",
]
ANGLICISMES = re.compile(r"\b(dashboards?|insights?|data)\b", re.IGNORECASE)
# deux-points, point-virgule, points d'interrogation et d'exclamation collés au mot précédent, en prose française
PONCTUATION = re.compile(r"[A-Za-zÀ-ÿ0-9»)\]][;?!:](?=\s|$)")
EXTENSIONS_PROSE = {".md", ".qmd"}
EXTENSIONS_CODE = {".py", ".R", ".sql", ".yml", ".yaml", ".scss", ".typ", ".toml", ".csv", ".json", ".sh"}
EXCLUS = {"uv.lock", "outils/controle_redaction.py"}


def fichiers_suivis() -> list[Path]:
    sortie = subprocess.run(["git", "ls-files"], cwd=RACINE, capture_output=True, text=True, check=True).stdout.split("\n")
    return [RACINE / f for f in sortie if f and f not in EXCLUS and (RACINE / f).suffix in EXTENSIONS_PROSE | EXTENSIONS_CODE]


def nettoyer_prose(ligne: str) -> str:
    ligne = re.sub(r"`[^`]*`", "", ligne)
    ligne = re.sub(r"\]\([^)]*\)", "]", ligne)
    ligne = re.sub(r"https?://\S+", "", ligne)
    ligne = re.sub(r"\{[^}]*\}", "", ligne)
    return ligne.replace("open data", "").replace("Open Data", "")


def lignes_prose(texte: str):
    dans_code, entete = False, texte.startswith("---")
    for n, ligne in enumerate(texte.split("\n"), 1):
        if entete:
            if n > 1 and ligne.strip() == "---":
                entete = False
            continue
        if ligne.strip().startswith("```"):
            dans_code = not dans_code
            continue
        if not dans_code:
            yield n, ligne


def controler_texte(nom: str, texte: str, prose: bool) -> list[str]:
    alertes = []
    for n, ligne in enumerate(texte.split("\n"), 1):
        if TIRETS.search(ligne):
            alertes.append(f"{nom}:{n} tiret long ou demi-cadratin")
        if SYMBOLES.search(ligne):
            alertes.append(f"{nom}:{n} symbole ou emoji")
        bas = ligne.lower()
        for f in FORMULES:
            if re.search(rf"(?<![a-zà-ÿ]){re.escape(f)}", bas):
                alertes.append(f"{nom}:{n} formule à éviter « {f} »")
    if prose:
        for n, ligne in lignes_prose(texte):
            propre = nettoyer_prose(ligne)
            if ANGLICISMES.search(propre):
                alertes.append(f"{nom}:{n} anglicisme « {ANGLICISMES.search(propre).group(0)} »")
            if PONCTUATION.search(propre) and not propre.lstrip().startswith("|"):
                alertes.append(f"{nom}:{n} espace manquante avant la ponctuation : {propre.strip()[:70]}")
            if re.search(r'(?<![=\w])"[^"]+"', propre):
                alertes.append(f"{nom}:{n} guillemets droits en prose")
    return alertes


def textes_livrables():
    for pdf in sorted((RACINE / "livrables").rglob("*.pdf")):
        yield pdf.relative_to(RACINE), subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True).stdout
    classeurs = [x for x in sorted((RACINE / "livrables").rglob("*.xlsx")) if not x.name.startswith("~$")]
    for xlsx in classeurs + [RACINE / "cadrage" / "jalons.xlsx"]:
        classeur = load_workbook(xlsx, read_only=True)
        cellules = [str(v) for f in classeur.worksheets for ligne in f.iter_rows(values_only=True) for v in ligne if isinstance(v, str)]
        yield xlsx.relative_to(RACINE), "\n".join(cellules)
    for html in sorted((RACINE / "site").glob("*.qmd")):
        yield html.relative_to(RACINE), html.read_text(encoding="utf-8")


def main() -> int:
    alertes = []
    for f in fichiers_suivis():
        alertes += controler_texte(str(f.relative_to(RACINE)), f.read_text(encoding="utf-8", errors="ignore"),
                                   prose=f.suffix in EXTENSIONS_PROSE)
    for nom, texte in textes_livrables():
        alertes += controler_texte(str(nom), texte, prose=False)
    for a in alertes:
        print(a)
    print(f"{len(alertes)} alerte(s)")
    return 1 if alertes else 0


if __name__ == "__main__":
    sys.exit(main())
