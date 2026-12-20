// Gabarit des notes administratives du Département fictif.
// Les couleurs et la police viennent de charte/charte.yml, transmises par observatoire.notes_rendu (variable charte).
#let prune = rgb("#$charte.prune$")
#let vert-eau = rgb("#$charte.vert_eau$")
#let vert-eau-clair = rgb("#$charte.vert_eau_clair$")
#let texte = rgb("#$charte.texte$")
#let gris-fonce = rgb("#$charte.gris_fonce$")
#let gris = rgb("#$charte.gris$")
#let gris-clair = rgb("#$charte.gris_clair$")
#let police = "$police$"

// Titres numérotés des tableaux et des graphiques, placés au-dessus de l'élément
#let compteur-tableau = counter("tableau")
#let compteur-graphique = counter("graphique")
#let legende(type, corps) = {
  let compteur = if type == "tableau" { compteur-tableau } else { compteur-graphique }
  compteur.step()
  block(above: 1.2em, below: 0.5em, sticky: true, breakable: false)[
    #set par(justify: false)
    #text(weight: "semibold")[#(if type == "tableau" [Tableau] else [Graphique]) #context compteur.display() : #corps]
  ]
}

// Source, champ, note ou lecture, sous un tableau ou un graphique
#let mention(corps) = block(above: 0.5em, below: 1.1em)[
  #set text(size: 8.5pt, fill: gris-fonce)
  #set par(justify: false, leading: 0.5em, spacing: 0.4em)
  #corps
]

#let encadre(corps) = block(width: 100%, fill: vert-eau-clair, inset: (x: 10pt, y: 8pt), above: 1em, below: 1em, corps)

#let ligne-entete(libelle, valeur) = (text(weight: "semibold")[#libelle], valeur)

#let note(
  title: none, objet: none, date: none, reference: none, service: none, collectivite: none, destinataire: none,
  confidentialite: none, doc,
) = {
  set document(title: title)
  set page(
    paper: "a4", margin: (left: 2.3cm, right: 2.1cm, top: 2cm, bottom: 2cm),
    header: context {
      if counter(page).get().first() > 1 [
        #set text(size: 8pt, fill: gris-fonce)
        #title #h(1fr) #date
      ]
    },
    footer: context [
      #set text(size: 8pt, fill: gris-fonce)
      #collectivite, #service. Données simulées.
      #h(1fr) Page #counter(page).display() sur #counter(page).final().first()
    ],
  )
  set text(font: police, size: 10.5pt, lang: "fr", fill: texte)
  set par(justify: true, leading: 0.6em, spacing: 0.9em)
  set heading(numbering: "1.1.")
  show heading.where(level: 1): it => block(above: 1.4em, below: 0.6em, sticky: true)[
    #set text(size: 12pt, weight: "semibold", fill: prune)
    #counter(heading).display(it.numbering) #h(0.3em) #it.body
  ]
  show heading.where(level: 2): it => block(above: 1.1em, below: 0.5em, sticky: true)[
    #set text(size: 10.5pt, weight: "semibold", fill: texte)
    #counter(heading).display(it.numbering) #h(0.3em) #it.body
  ]
  set list(marker: [•], indent: 0.4em)
  set enum(indent: 0.4em)
  show table.cell: set text(size: 9pt)
  show table.cell: set par(justify: false, leading: 0.5em)
  set table(stroke: 0.5pt + gris-clair, inset: (x: 5pt, y: 4pt),
            fill: (x, y) => if y == 0 { vert-eau-clair } else { none })
  show table.cell.where(y: 0): set text(weight: "semibold")
  show link: set text(fill: prune)

  // en-tête de la note : émetteur, puis bloc de référence
  grid(columns: (1fr, auto),
    [
      #set par(justify: false, leading: 0.45em)
      #text(size: 11pt, weight: "semibold", fill: prune)[#collectivite] \
      #text(size: 9pt, fill: gris-fonce)[#service]
    ],
    align(right + bottom)[#text(size: 9pt, fill: gris-fonce)[#if reference != none [Réf. #reference]]],
  )
  v(1.4em)
  block(below: 0.9em)[#text(size: 16pt, weight: "semibold", fill: prune, title)]
  {
    set text(size: 10pt)
    set par(justify: false)
    let lignes = ()
    lignes += ligne-entete([De], service)
    if destinataire != none { lignes += ligne-entete([À], destinataire) }
    if objet != none { lignes += ligne-entete([Objet], objet) }
    if date != none { lignes += ligne-entete([Date], date) }
    if confidentialite != none { lignes += ligne-entete([Diffusion], confidentialite) }
    grid(columns: (2.2cm, 1fr), row-gutter: 0.55em, ..lignes)
  }
  v(0.7em)
  line(length: 100%, stroke: 0.5pt + gris)
  v(0.5em)
  doc
}
