library(shiny)
library(bslib)
library(ggplot2)

source("R/projection.R")

# couleurs de la charte (charte/charte.yml, copiée dans donnees/charte.json par `python -m observatoire.charte`)
charte <- jsonlite::fromJSON("donnees/charte.json")
COUL <- charte$couleurs
PRUNE <- COUL$prune; VERT_EAU <- COUL$vert_eau; ANIS <- COUL$anis; TEXTE <- COUL$texte
GRIS_FONCE <- COUL$gris_fonce; GRIS <- COUL$gris; GRIS_CLAIR <- COUL$gris_clair; FOND <- COUL$fond
COULEURS_CAT <- c(A = PRUNE, B = VERT_EAU, C = GRIS)

cohortes <- read.csv("donnees/cohortes.csv")
taux <- read.csv("donnees/taux_depart_observes.csv")
base <- jsonlite::fromJSON("donnees/base_2025.json")
parametres <- jsonlite::fromJSON("donnees/parametres.json")
historique <- read.csv("donnees/masse_salariale_historique.csv")

nombre <- function(x, d = 0) formatC(x, format = "f", digits = d, big.mark = "\u202f", decimal.mark = ",")
pourcent <- function(x, d = 1) paste0(nombre(100 * x, d), "\u00a0%")

theme_charte <- function() {
  theme_minimal(base_size = 13, base_family = "sans") +
    theme(panel.grid.minor = element_blank(), panel.grid.major.x = element_blank(),
          panel.grid.major.y = element_line(colour = GRIS_CLAIR), plot.title.position = "plot",
          plot.title = element_text(colour = PRUNE, face = "bold", size = 14), text = element_text(colour = TEXTE),
          axis.text = element_text(colour = TEXTE), axis.line.x = element_line(colour = GRIS),
          legend.position = "top", legend.justification = "left", axis.title = element_text(colour = GRIS_FONCE))
}

# polices de la charte, servies par l'application depuis www/polices/ (copiées par `python -m observatoire.charte`) ;
# déclarées dans la page avec des chemins relatifs, valables quel que soit le dossier où l'application est servie
face <- function(famille, fichier, poids, style = "normal")
  sprintf("@font-face { font-family: '%s'; src: url('polices/%s') format('woff2'); font-weight: %s; font-style: %s; font-display: swap; }",
          famille, fichier, poids, style)
polices <- tags$head(tags$style(HTML(paste(
  face(charte$police, "SourceSans3-Regular.ttf.woff2", "400"), face(charte$police, "SourceSans3-It.ttf.woff2", "400", "italic"),
  face(charte$police, "SourceSans3-Semibold.ttf.woff2", "600 700"),
  face(charte$police_titre, paste0(gsub(" ", "", charte$police_titre), "-Titre.woff2"), "600 700")))))

theme <- bs_theme(version = 5, primary = PRUNE, secondary = GRIS_FONCE, bg = COUL$blanc, fg = TEXTE,
                  base_font = font_collection(charte$police, "Arial", "sans-serif"),
                  heading_font = font_collection(charte$police_titre, "Arial", "sans-serif"), "headings-font-weight" = 600,
                  "navbar-bg" = COUL$blanc, "card-border-color" = GRIS_CLAIR, "card-cap-bg" = COUL$blanc,
                  "border-radius" = "2px", "headings-color" = PRUNE, "card-box-shadow" = "none") |>
  bs_add_rules(sprintf(".navbar-brand { font-family: $headings-font-family; font-weight: 700; color: %s !important; }
                        .chiffres { width: auto !important; min-width: 460px; max-width: 640px; } .shiny-table thead th { background: %s; }
                        .chiffres th { background: %s; font-weight: 600; } .chiffres td, .chiffres th { border: 1px solid %s; padding: 4px 8px; }
                        .chiffres td.valeur { text-align: right; font-variant-numeric: tabular-nums; } .source { color: %s; font-size: .85rem; }",
                       PRUNE, COUL$vert_eau_clair, COUL$vert_eau_clair, GRIS_CLAIR, GRIS_FONCE))

# chiffres clés : un tableau simple plutôt que des tuiles
chiffres <- function(titre, lignes) card(
  fill = FALSE,
  card_header(titre),
  tags$table(class = "chiffres", tags$tr(tags$th("Indicateur"), tags$th("Valeur", style = "text-align:right")),
             lapply(lignes, function(l) tags$tr(tags$td(l[[2]]), tags$td(class = "valeur", textOutput(l[[1]], inline = TRUE))))),
  p(class = "source", "Source : infocentre RH, agents sur emploi permanent au 30 septembre 2026, projection selon les paramètres choisis. Données simulées.")
)

ui <- page_navbar(
  title = "Prospective RH : départs et masse salariale",
  theme = theme,
  header = polices,
  fillable = FALSE,
  sidebar = sidebar(
    width = 320,
    h5("Départs"),
    sliderInput("multiplicateur", "Propension au départ (1 = taux observés)", min = 0.6, max = 1.4, value = 1, step = 0.05),
    sliderInput("remplacement", "Taux de remplacement des départs (%)", min = 50, max = 100, value = 100, step = 5),
    h5("Rémunérations"),
    sliderInput("gvt", "GVT positif (% par an)", min = 0, max = 2.5, value = 1.2, step = 0.1),
    sliderInput("noria", "Écart de coût entre partant et remplaçant (%)", min = 0, max = 35, value = 18, step = 1),
    sliderInput("point", "Revalorisation du point d'indice dès 2027 (% par an)", min = 0, max = 3, value = 0, step = 0.25),
    sliderInput("cnracl_apres", "Hausse du taux CNRACL après 2028 (points par an)", min = 0, max = 3, value = 0, step = 0.5),
    p(class = "small text-muted", "Situation au 30 septembre 2026. Département fictif, données simulées.")
  ),
  nav_panel(
    "Départs à la retraite",
    chiffres("Départs à la retraite attendus", list(
      list("d5", "Départs d'ici septembre 2031"), list("p5", "Part des agents en poste"),
      list("d10", "Départs d'ici septembre 2036"), list("p10", "Part des agents en poste"))),
    card(card_header("Départs attendus par année et par catégorie"), plotOutput("graphe_departs", height = 330)),
    card(card_header("Détail par catégorie"), tableOutput("table_categories"))
  ),
  nav_panel(
    "Pyramide des âges",
    layout_columns(
      card(card_header("Agents en poste au 30 septembre 2026, et ceux qui le seraient encore"),
           radioButtons("horizon", NULL, choices = c("Dans 5 ans" = 5, "Dans 10 ans" = 10), inline = TRUE),
           plotOutput("pyramide", height = 470)),
      card(card_header("Lecture"),
           p("Les barres claires montrent la pyramide actuelle. Les barres foncées montrent les agents actuels encore en poste
              à l'horizon choisi, vieillis d'autant, après application des taux de départ à la retraite et avant tout recrutement.
              Le vide qui apparaît en bas de la pyramide mesure ce que les recrutements devront combler ; les autres départs
              (mutations, démissions, fins de contrat) l'agrandiraient encore."),
           p("Les âges des cohortes de moins de 5 agents ont été regroupés avec l'âge voisin avant publication."),
           col_widths = c(8, 4))
    )
  ),
  nav_panel(
    "Masse salariale",
    chiffres("Masse salariale projetée", list(
      list("masse_2028", "Masse salariale 2028"), list("cnracl_2028", "Effet CNRACL cumulé 2026-2028"),
      list("masse_2031", "Masse salariale 2031"), list("evol", "Évolution 2025-2031"))),
    card(card_header("Coût de l'emploi permanent (millions d'euros, charges comprises)"), plotOutput("graphe_masse", height = 300)),
    card(card_header("Décomposition annuelle de l'évolution (millions d'euros)"), plotOutput("graphe_effets", height = 300))
  ),
  nav_panel(
    "Méthode",
    card(
      h4("Départs"),
      p("La projection suit les agents en poste au 30 septembre 2026. Chaque année, on applique à chaque âge le taux de départ
         à la retraite observé dans la collectivité entre septembre 2024 et septembre 2026 (deux années regroupées pour stabiliser
         les taux). Le départ est certain à 66 ans révolus, la limite d'âge étant fixée à 67 ans. Le curseur de propension multiplie
         tous les taux, pour représenter un report ou une anticipation des départs."),
      tableOutput("table_taux"),
      h4("Masse salariale"),
      p("Point de départ : coût total chargé de l'emploi permanent en 2025. Chaque année, la masse évolue du GVT positif
         (avancements d'échelon et de grade), de la revalorisation éventuelle du point d'indice appliquée à la part indiciaire,
         de l'effet de noria (un remplaçant coûte moins cher que le partant), des économies liées aux départs non remplacés et de
         la hausse du taux employeur CNRACL appliquée au traitement indiciaire des fonctionnaires (décret n° 2025-86 jusqu'en 2028)."),
      p("C'est un calcul d'ordre de grandeur destiné au dialogue budgétaire, pas une prévision : il ne tient compte ni des mesures
         catégorielles, ni des créations de postes, ni de l'évolution du régime indemnitaire.")
    )
  )
)

server <- function(input, output, session) {
  taux_cnracl <- reactive({
    t <- unlist(parametres$taux_cnracl)
    for (a in 2029:2036) t[as.character(a)] <- t[["2028"]] + (a - 2028) * input$cnracl_apres / 100
    t
  })
  departs <- reactive(projeter_departs(cohortes, taux, input$multiplicateur))
  masse <- reactive(projeter_masse(departs(), base, taux_cnracl(), gvt = input$gvt / 100, ecart_noria = input$noria / 100,
                                   remplacement = input$remplacement / 100, hausse_point = input$point / 100))
  effectif <- sum(cohortes$agents)
  cumul <- function(fin) sum(departs()$departs[departs()$annee <= fin])

  output$d5 <- renderText(nombre(round(cumul(2031), -1)))
  output$p5 <- renderText(pourcent(cumul(2031) / effectif, 0))
  output$d10 <- renderText(nombre(round(cumul(2036), -1)))
  output$p10 <- renderText(pourcent(cumul(2036) / effectif, 0))

  output$graphe_departs <- renderPlot({
    d <- departs()
    totaux <- stats::aggregate(departs ~ annee, data = d, FUN = sum)
    ggplot(d, aes(factor(annee), departs, fill = factor(categorie, levels = c("C", "B", "A")))) +
      geom_col(width = 0.7) +
      geom_text(data = totaux, aes(factor(annee), departs, label = nombre(departs)), inherit.aes = FALSE,
                vjust = -0.4, colour = GRIS_FONCE, size = 3.8) +
      scale_fill_manual(values = COULEURS_CAT, breaks = c("A", "B", "C"), labels = paste("Catégorie", c("A", "B", "C")), name = NULL) +
      scale_y_continuous(expand = expansion(mult = c(0, 0.12))) +
      labs(x = "Année (douze mois jusqu'en septembre)", y = "Départs") + theme_charte()
  })

  output$table_categories <- renderTable({
    d <- departs()
    eff <- stats::aggregate(agents ~ categorie, data = cohortes, FUN = sum)
    c5 <- stats::aggregate(departs ~ categorie, data = d[d$annee <= 2031, ], FUN = sum)
    c10 <- stats::aggregate(departs ~ categorie, data = d, FUN = sum)
    data.frame(`Catégorie` = eff$categorie, `Agents en poste` = nombre(eff$agents),
               `Départs à 5 ans` = nombre(c5$departs), `Part à 5 ans` = pourcent(c5$departs / eff$agents, 0),
               `Départs à 10 ans` = nombre(c10$departs), `Part à 10 ans` = pourcent(c10$departs / eff$agents, 0),
               check.names = FALSE)
  }, align = "lrrrrr")

  output$pyramide <- renderPlot({
    h <- as.integer(input$horizon)
    actuel <- stats::aggregate(agents ~ age + sexe, data = cohortes, FUN = sum)
    futur <- stats::aggregate(agents ~ age + sexe, data = population_restante(cohortes, taux, input$multiplicateur, h), FUN = sum)
    signe <- function(d) transform(d, valeur = ifelse(sexe == "F", agents, -agents))
    ggplot() +
      geom_col(data = signe(actuel), aes(age, valeur), fill = GRIS_CLAIR, width = 1) +
      geom_col(data = signe(futur), aes(age, valeur, fill = sexe), width = 0.6) +
      scale_fill_manual(values = c(F = VERT_EAU, M = PRUNE), labels = c(F = "Femmes", M = "Hommes"), name = NULL) +
      scale_y_continuous(labels = function(x) nombre(abs(x))) +
      coord_flip() + labs(x = "Âge", y = "Agents") + theme_charte() +
      theme(panel.grid.major.x = element_line(colour = GRIS_CLAIR), panel.grid.major.y = element_blank())
  })

  output$masse_2028 <- renderText(paste(nombre(masse()$masse[masse()$annee == 2028] / 1e6, 1), "M€"))
  output$cnracl_2028 <- renderText(paste0("+", nombre(sum(masse()$effet_cnracl[masse()$annee <= 2028]) / 1e6, 1), " M€"))
  output$masse_2031 <- renderText(paste(nombre(masse()$masse[masse()$annee == 2031] / 1e6, 1), "M€"))
  output$evol <- renderText(pourcent(masse()$masse[masse()$annee == 2031] / base$masse_2025 - 1))

  output$graphe_masse <- renderPlot({
    m <- rbind(data.frame(annee = 2025, masse = base$masse_2025, type = "Réalisé"),
               data.frame(annee = masse()$annee, masse = masse()$masse, type = "Projeté"))
    ggplot(m, aes(annee, masse / 1e6)) +
      geom_line(colour = PRUNE, linewidth = 1.1) +
      geom_point(aes(colour = type), size = 2.6) +
      scale_colour_manual(values = c("Réalisé" = VERT_EAU, "Projeté" = PRUNE), name = NULL) +
      scale_x_continuous(breaks = 2025:2036) +
      scale_y_continuous(labels = function(x) nombre(x)) +
      labs(x = NULL, y = "Millions d'euros") + theme_charte()
  })

  output$graphe_effets <- renderPlot({
    m <- masse()
    effets <- rbind(
      data.frame(annee = m$annee, effet = "GVT positif", valeur = m$effet_gvt),
      data.frame(annee = m$annee, effet = "Point d'indice", valeur = m$effet_point),
      data.frame(annee = m$annee, effet = "CNRACL", valeur = m$effet_cnracl),
      data.frame(annee = m$annee, effet = "Noria", valeur = m$effet_noria),
      data.frame(annee = m$annee, effet = "Départs non remplacés", valeur = m$effet_non_remplacement))
    effets <- effets[abs(effets$valeur) > 0, ]
    ggplot(effets, aes(factor(annee), valeur / 1e6, fill = effet)) +
      geom_col(width = 0.7) + geom_hline(yintercept = 0, colour = GRIS) +
      scale_fill_manual(values = c("GVT positif" = PRUNE, "CNRACL" = VERT_EAU, "Point d'indice" = ANIS,
                                   "Noria" = GRIS, "Départs non remplacés" = GRIS_CLAIR), name = NULL) +
      labs(x = NULL, y = "Millions d'euros") + theme_charte()
  })

  output$table_taux <- renderTable(
    data.frame(`Âge en début d'année` = ifelse(taux$age == max(taux$age), paste(taux$age, "ans et plus"), paste(taux$age, "ans")),
               `Agents observés` = nombre(taux$agents), `Départs` = nombre(taux$departs),
               `Taux annuel` = pourcent(taux$taux_depart), check.names = FALSE),
    align = "lrrr")
}

shinyApp(ui, server)
