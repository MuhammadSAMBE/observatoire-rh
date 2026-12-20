"""Mise en forme commune des classeurs Excel, sur le modèle des publications statistiques (bilan social, INSEE, DREES).

Chaque feuille porte un titre simple et un sous-titre. Les tableaux sont numérotés dans tout le classeur
(« Tableau 1 : ... »), avec un en-tête sur fond vert d'eau clair, des bordures fines, puis la source et une note de
lecture. Les graphiques sont des graphiques Excel classiques, numérotés de la même façon, avec leur source.
"""

import math
from dataclasses import dataclass, field

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from observatoire.charte import (COLLECTIVITE, GRIS, GRIS_CLAIR, GRIS_FONCE, POLICE_EXCEL, PRUNE, SERIES, SERVICE, TEXTE,
                                 VERT_EAU_CLAIR, sans_diese)

FIN = Side(style="thin", color=sans_diese(GRIS_CLAIR))
FIN_FONCE = Side(style="thin", color=sans_diese(GRIS))
BORDURE = Border(left=FIN, right=FIN, top=FIN, bottom=FIN)
BORDURE_ENTETE = Border(left=FIN, right=FIN, top=FIN_FONCE, bottom=FIN_FONCE)
FOND_ENTETE = PatternFill("solid", fgColor=sans_diese(VERT_EAU_CLAIR))
HAUTEUR_LIGNE_CM = 0.53


def police(taille: float = 10, gras: bool = False, couleur: str = TEXTE, italique: bool = False) -> Font:
    return Font(name=POLICE_EXCEL, size=taille, bold=gras, italic=italique, color=sans_diese(couleur))


def _vide(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v)) or v is pd.NA or v is pd.NaT


@dataclass
class Feuille:
    classeur: "Classeur"
    ws: Worksheet
    ligne: int = 4
    largeur_texte: int = field(default=8)

    def texte(self, texte: str, taille: float = 9, italique: bool = False, gras: bool = False, couleur: str = TEXTE,
              colonnes: int | None = None) -> int:
        """Paragraphe sur `colonnes` colonnes fusionnées (largeur du dernier tableau par défaut), avec retour à la ligne."""
        colonnes = colonnes or self.largeur_texte
        cellule = self.ws.cell(self.ligne, 2, texte)
        cellule.font = police(taille, gras, couleur, italique)
        cellule.alignment = Alignment(wrap_text=True, vertical="top")
        if colonnes > 1:
            self.ws.merge_cells(start_row=self.ligne, start_column=2, end_row=self.ligne, end_column=1 + colonnes)
        largeur = sum((self.ws.column_dimensions[get_column_letter(2 + j)].width or 10) for j in range(colonnes))
        lignes = max(1, math.ceil(len(texte) * taille / 10 / max(largeur * 1.15, 1)))
        self.ws.row_dimensions[self.ligne].height = max(13.5, 13.5 * lignes * taille / 9)
        self.ligne += 1
        return self.ligne - 1

    def tableau(self, titre: str, entetes: list[str], lignes: list[list], formats: list[str | None], source: str,
                lecture: str | None = None, note: str | None = None, largeurs: list[float] | None = None,
                gras: set[int] | None = None, alignement_texte: str = "top") -> tuple[int, int, int]:
        """Écrit un tableau numéroté ; renvoie (ligne d'en-tête, première ligne, dernière ligne)."""
        ws = self.ws
        if largeurs:
            for j, largeur in enumerate(largeurs):
                ws.column_dimensions[get_column_letter(2 + j)].width = largeur
        self.largeur_texte = len(entetes)
        numero = self.classeur.numero_tableau()
        self.texte(f"Tableau {numero} : {titre}", taille=10, gras=True)
        entete = self.ligne
        for j, libelle in enumerate(entetes):
            c = ws.cell(entete, 2 + j, libelle)
            c.font = police(9.5, True)
            c.fill = FOND_ENTETE
            c.border = BORDURE_ENTETE
            c.alignment = Alignment(horizontal="left" if formats[j] is None else "right", vertical="center", wrap_text=True)
        largeurs_effectives = [(ws.column_dimensions[get_column_letter(2 + j)].width or 10) for j in range(len(entetes))]
        ws.row_dimensions[entete].height = 13.5 * max(math.ceil(len(t) / max(l * 1.1, 1)) for t, l in zip(entetes, largeurs_effectives))
        for i, valeurs in enumerate(lignes):
            r = entete + 1 + i
            hauteur = max((math.ceil(len(str(v)) / max(largeurs_effectives[j] * 1.15, 1))
                           for j, (v, fmt) in enumerate(zip(valeurs, formats)) if fmt is None and not _vide(v)), default=1)
            if hauteur > 1:
                ws.row_dimensions[r].height = 13 * hauteur + 2
            for j, (v, fmt) in enumerate(zip(valeurs, formats)):
                c = ws.cell(r, 2 + j, None if _vide(v) else v)
                c.font = police(9.5, bool(gras and i in gras))
                c.border = BORDURE
                if fmt:
                    c.number_format = fmt
                    c.alignment = Alignment(horizontal="right", vertical=alignement_texte)
                else:
                    c.alignment = Alignment(wrap_text=True, vertical=alignement_texte)
        derniere = entete + len(lignes)
        self.ligne = derniere + 1
        self.texte(f"Source : {source}", taille=8.5, italique=True, couleur=GRIS_FONCE)
        if note:
            self.texte(f"Note : {note}", taille=8.5, italique=True, couleur=GRIS_FONCE)
        if lecture:
            self.texte(f"Lecture : {lecture}", taille=8.5, italique=True, couleur=GRIS_FONCE)
        self.ligne += 1
        return entete, entete + 1, derniere

    def graphique(self, graphique: BarChart | LineChart, titre: str, source: str, lecture: str | None = None) -> None:
        """Place un graphique numéroté sous la position courante, avec sa source."""
        numero = self.classeur.numero_graphique()
        self.texte(f"Graphique {numero} : {titre}", taille=10, gras=True)
        self.ws.add_chart(graphique, f"B{self.ligne}")
        self.ligne += math.ceil(graphique.height / HAUTEUR_LIGNE_CM) + 1
        self.texte(f"Source : {source}", taille=8.5, italique=True, couleur=GRIS_FONCE)
        if lecture:
            self.texte(f"Lecture : {lecture}", taille=8.5, italique=True, couleur=GRIS_FONCE)
        self.ligne += 1


class Classeur:
    """Classeur à la charte : feuilles titrées, tableaux et graphiques numérotés en continu."""

    def __init__(self, titre: str) -> None:
        self.wb = Workbook()
        self.wb.remove(self.wb.active)
        self.titre = titre
        self.tableaux = 0
        self.graphiques = 0
        self._donnees: Worksheet | None = None
        self._ligne_donnees = 4

    def numero_tableau(self) -> int:
        self.tableaux += 1
        return self.tableaux

    def numero_graphique(self) -> int:
        self.graphiques += 1
        return self.graphiques

    def feuille(self, nom: str, sous_titre: str, titre: str | None = None) -> Feuille:
        ws = self.wb.create_sheet(nom)
        ws.sheet_view.showGridLines = False
        ws.column_dimensions["A"].width = 2
        ws["B1"].value = titre or self.titre
        ws["B1"].font = police(14, True, PRUNE)
        ws["B2"].value = sous_titre
        ws["B2"].font = police(10, couleur=GRIS_FONCE)
        ws.row_dimensions[1].height = 21
        ws.page_setup.orientation = "landscape"
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.oddFooter.left.text = f"{COLLECTIVITE}, {SERVICE}. Données simulées."
        ws.oddFooter.left.size = 8
        ws.oddFooter.right.text = "Page &P sur &N"
        ws.oddFooter.right.size = 8
        return Feuille(self, ws)

    def donnees_graphique(self, titre: str, entetes: list[str], lignes: list[list], formats: list[str | None]
                          ) -> tuple[Worksheet, int, int]:
        """Données d'un graphique, regroupées dans le dernier onglet ; renvoie (feuille, ligne d'en-tête, dernière ligne)."""
        if self._donnees is None:
            self._donnees = self.feuille("Données des graphiques", "Valeurs représentées dans les graphiques du classeur").ws
            for col, largeur in zip("BCDE", [44, 14, 14, 14]):
                self._donnees.column_dimensions[col].width = largeur
        ws, ligne = self._donnees, self._ligne_donnees
        ws.cell(ligne, 2, titre).font = police(10, True)
        for j, e in enumerate(entetes):
            c = ws.cell(ligne + 1, 2 + j, e)
            c.font, c.fill, c.border = police(9.5, True), FOND_ENTETE, BORDURE_ENTETE
            c.alignment = Alignment(horizontal="left" if formats[j] is None else "right")
        for i, valeurs in enumerate(lignes):
            for j, (v, fmt) in enumerate(zip(valeurs, formats)):
                c = ws.cell(ligne + 2 + i, 2 + j, v)
                c.font, c.border = police(9.5), BORDURE
                if fmt:
                    c.number_format = fmt
        self._ligne_donnees = ligne + len(lignes) + 4
        return ws, ligne + 1, ligne + 1 + len(lignes)

    def enregistrer(self, chemin) -> None:
        if self._donnees is not None:
            self.wb.move_sheet(self._donnees, offset=len(self.wb.sheetnames) - 1 - self.wb.index(self._donnees))
        self.wb.save(chemin)


# Graphiques Excel classiques

def _trait(couleur: str, largeur: int = 9525) -> GraphicalProperties:
    return GraphicalProperties(ln=LineProperties(solidFill=sans_diese(couleur), w=largeur))


def styliser(graphique: BarChart | LineChart, format_valeurs: str, legende: bool = False) -> None:
    """Sans titre interne (le titre numéroté est dans la feuille), quadrillage gris clair, axes visibles."""
    graphique.title = None
    graphique.style = 2
    graphique.legend = None
    if legende:
        from openpyxl.chart.legend import Legend
        graphique.legend = Legend()
        graphique.legend.position = "b"
    graphique.y_axis.numFmt = format_valeurs
    graphique.y_axis.majorGridlines.spPr = _trait(GRIS_CLAIR)
    graphique.y_axis.spPr = _trait(GRIS)
    graphique.x_axis.spPr = _trait(GRIS)
    graphique.x_axis.delete = False
    graphique.y_axis.delete = False
    for i, serie in enumerate(graphique.series):
        couleur = sans_diese(SERIES[i % len(SERIES)])
        if isinstance(graphique, LineChart):
            serie.graphicalProperties.line.solidFill = couleur
            serie.graphicalProperties.line.width = 22000
            serie.smooth = False
        else:
            serie.graphicalProperties.solidFill = couleur
            serie.graphicalProperties.line.solidFill = couleur
