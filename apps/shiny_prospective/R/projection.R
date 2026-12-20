# Projection des départs à la retraite et de la masse salariale.
# Même méthode que src/observatoire/prospective.py : les deux implémentations sont comparées dans tests/.

probabilite_depart <- function(age, taux, multiplicateur = 1) {
  age_max_observe <- max(taux$age)
  p <- taux$taux_depart[match(pmin(age, age_max_observe), taux$age)]
  p[is.na(p)] <- 0
  p <- pmin(1, p * multiplicateur)
  p[age >= 66] <- 1
  p
}

projeter_departs <- function(cohortes, taux, multiplicateur = 1, annee_debut = 2027, horizon = 10) {
  reste <- cohortes$agents
  lignes <- vector("list", horizon)
  for (k in seq_len(horizon) - 1) {
    p <- probabilite_depart(cohortes$age + k, taux, multiplicateur)
    departs <- reste * p
    reste <- reste - departs
    lignes[[k + 1]] <- data.frame(annee = annee_debut + k, categorie = cohortes$categorie, departs = departs)
  }
  out <- do.call(rbind, lignes)
  stats::aggregate(departs ~ annee + categorie, data = out, FUN = sum)
}

# Population restante par âge en fin d'horizon (agents actuels seulement)
population_restante <- function(cohortes, taux, multiplicateur = 1, annees = 5) {
  reste <- cohortes$agents
  for (k in seq_len(annees) - 1) {
    reste <- reste * (1 - probabilite_depart(cohortes$age + k, taux, multiplicateur))
  }
  transform(cohortes, age = age + annees, agents = reste)
}

projeter_masse <- function(departs, base, taux_cnracl, gvt = 0.012, ecart_noria = 0.18, remplacement = 1,
                           hausse_point = 0, annee_debut = 2027, horizon = 10) {
  par_annee <- stats::aggregate(departs ~ annee, data = departs, FUN = sum)
  effectif <- base$effectif
  masse <- base$masse_2025
  tib <- base$tib_titulaires_2025
  dernier <- max(as.integer(names(taux_cnracl)))
  taux_annee <- function(a) if (as.character(a) %in% names(taux_cnracl)) taux_cnracl[[as.character(a)]] else taux_cnracl[[as.character(dernier)]]
  lignes <- list()
  for (annee in 2026:(annee_debut + horizon - 1)) {
    n <- if (annee %in% par_annee$annee) par_annee$departs[par_annee$annee == annee] else if (annee < annee_debut) par_annee$departs[1] else 0
    point <- if (annee >= annee_debut) hausse_point else 0
    cout_moyen <- masse / effectif
    noria <- n * remplacement * cout_moyen * ecart_noria
    non_remplacement <- n * (1 - remplacement) * cout_moyen
    effet_cnracl <- (taux_annee(annee) - taux_annee(annee - 1)) * tib
    effet_gvt <- masse * gvt
    effet_point <- masse * point * base$part_indiciaire
    masse <- masse + effet_gvt + effet_point - noria - non_remplacement + effet_cnracl
    tib <- tib * (1 + gvt + point) * (1 - n * (1 - remplacement) / effectif)
    effectif <- effectif - n * (1 - remplacement)
    lignes[[length(lignes) + 1]] <- data.frame(
      annee = annee, masse = masse, effet_gvt = effet_gvt, effet_noria = -noria, effet_point = effet_point,
      effet_cnracl = effet_cnracl, effet_non_remplacement = -non_remplacement, effectif = effectif, departs = n)
  }
  do.call(rbind, lignes)
}
