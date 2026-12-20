# Planning de la première phase

Mise en situation : le calendrier ci-dessous est celui d'un projet fictif mené dans le Département fictif. Les dates réalisées et les écarts sont suivis dans [jalons.csv](jalons.csv) et [jalons.xlsx](jalons.xlsx).

```mermaid
gantt
    title Observatoire RH, phase 1 (septembre à décembre 2026)
    dateFormat YYYY-MM-DD
    axisFormat %d/%m

    section Cadrage
    Entretiens avec les directions       :done, c1, 2026-09-01, 8d
    Note de cadrage et comité de pilotage :milestone, done, j1, 2026-09-18, 0d

    section Données
    Extraction SIRH et données ouvertes  :done, d1, 2026-09-14, 12d
    Contrôles qualité et pseudonymisation :done, d2, after d1, 9d
    Contrôles opérationnels               :milestone, done, j2, 2026-10-09, 0d

    section Infocentre
    Modèle en étoile et dbt               :done, i1, 2026-10-05, 15d
    Recette de l'infocentre               :milestone, done, j3, 2026-10-23, 0d

    section Restitutions
    Bilans 2025 et T3 2026                :done, r1, 2026-10-26, 14d
    Diffusion des bilans                  :milestone, done, j4, 2026-11-13, 0d
    Tableau de bord des directions        :done, r2, 2026-11-09, 14d
    Ouverture aux directions              :milestone, done, j5, 2026-11-27, 0d

    section Études
    Diagnostic territorial                :done, e1, 2026-11-16, 12d
    Études prospective et d'impact        :done, e2, 2026-11-16, 15d
    Présentation en comité de direction   :milestone, done, j6, 2026-12-04, 0d
    Synthèse pour la direction            :done, e3, 2026-12-07, 9d
    Comité de pilotage de clôture         :milestone, done, j7, 2026-12-18, 0d

    section Suite
    Guide de passation et formation       :active, p1, 2026-12-14, 20d
    Branchement sur l'extraction réelle   :p2, 2027-01-11, 15d
    Publication du jeu open data          :milestone, j9, 2027-01-29, 0d
```
