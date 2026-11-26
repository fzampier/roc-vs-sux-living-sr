# Sensitivity analysis 7 (protocol v1.1, Data synthesis): frequentist common-effect Mantel-Haenszel and random-effects
# REML with the Hartung-Knapp adjustment (meta), for every row of analysis/data/analyses.csv with model frequentist.
# meta drops trials with no events in either arm (its default); the note names them. REML with Hartung-Knapp needs
# two or more trials with events. Writes analysis/output/rct_frequentist.csv.
#
# Usage, from the repository root: Rscript analysis/R/frequentist.R

suppressPackageStartupMessages(library(meta))

DATA <- "analysis/data"
OUT <- "analysis/output"

arms <- read.csv(file.path(DATA, "rct_arms.csv"), colClasses = "character")
manifest <- read.csv(file.path(DATA, "analyses.csv"), colClasses = "character")
rows <- manifest[manifest$status == "run" & manifest$model == "frequentist", ]

results <- lapply(seq_len(nrow(rows)), function(r) {
  a <- rows[r, ]
  studies <- strsplit(a$studies, ";")[[1]]
  counts <- strsplit(a$counts, ";")[[1]]
  d <- do.call(rbind, lapply(seq_along(studies), function(i) {
    s <- arms[arms$study == studies[i] & arms$outcome == a$outcome & arms$counts == counts[i], ]
    roc <- s[s$agent == "rocuronium", ]
    sux <- s[s$agent == "succinylcholine", ]
    stopifnot(nrow(roc) == 1, nrow(sux) == 1)
    data.frame(study = studies[i], e_roc = as.integer(roc$events), n_roc = as.integer(roc$total),
               e_sux = as.integer(sux$events), n_sux = as.integer(sux$total))
  }))
  zero <- d$study[d$e_roc == 0 & d$e_sux == 0]
  random <- nrow(d) - length(zero) >= 2
  m <- metabin(e_roc, n_roc, e_sux, n_sux, studlab = study, data = d, sm = "OR", method = "MH", common = TRUE,
               random = random, method.tau = "REML", method.random.ci = "HK")
  data.frame(analysis = a$analysis, mh_or = exp(m$TE.common), mh_low = exp(m$lower.common),
             mh_high = exp(m$upper.common),
             reml_hk_or = if (random) exp(m$TE.random) else NA, reml_hk_low = if (random) exp(m$lower.random) else NA,
             reml_hk_high = if (random) exp(m$upper.random) else NA, i2 = if (random) m$I2 else NA,
             note = paste(c(if (length(zero)) paste("double zero dropped by meta:", paste(zero, collapse = ", ")),
                            if (!random) "one trial with events: no random-effects model"), collapse = "; "))
})

dir.create(OUT, showWarnings = FALSE, recursive = TRUE)
write.csv(do.call(rbind, results), file.path(OUT, "rct_frequentist.csv"), row.names = FALSE, na = "")
