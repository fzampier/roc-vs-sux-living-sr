# ESM Figures S1 and S2 for R1: analysis/output/rob_plot.csv plus the two results in output/rob_added.csv, with the R1 outcome labels.
# The plotting function is the one in analysis/R/reporting.R. Run from the repo root: Rscript manuscript/revision_R1/rob_figures_R1.R
suppressPackageStartupMessages(library(ggplot2))
src <- readLines("analysis/R/reporting.R", encoding = "UTF-8")
from <- grep("^not_assessed <-", src); to <- grep('^plot_rob\\("rob2"', src) - 1
rd <- function(f) read.csv(f, stringsAsFactors = FALSE, encoding = "UTF-8")
rob <- rd("analysis/output/rob_plot.csv")
captions <- rd("analysis/output/rob_captions.csv")
captions <- captions[!grepl("not assessed:", captions$line, fixed = TRUE), ]
figures <- "manuscript/revision_R1/figures"
eval(parse(text = src[from:to]))
add <- rd("manuscript/revision_R1/output/rob_added.csv")
new_rows <- function(study, like, outcome, label) {
  d <- rob[rob$study == study & rob$outcome == like, ]
  j <- add[add$study == study, ]
  key <- c(B = "Triage", overall = "Overall")
  k <- ifelse(j$domain %in% names(key), key[j$domain], paste0("D", j$domain))
  d$judgement <- ifelse(d$column %in% k, j$judgement[match(d$column, k)], not_assessed)
  d$outcome <- outcome; d$result <- label
  at <- max(which(rob$study == study & rob$group == d$group[1]))
  rbind(rob[seq_len(at), ], d, rob[-seq_len(at), ])
}
rob <- new_rows("marsch2011", "first_attempt_success", "failed_intubation_rescue", "Marsch 2011: Failed intubation requiring a rescue airway")
rob <- new_rows("simmer2026", "cardiac_arrest", "bradycardia_arrhythmia", "Simmer 2026: Bradycardia or arrhythmia")
r <- rob$tool == "rob2"
rob$result[r] <- sub("Bradycardia or arrhythmia", "Ventricular arrhythmia", rob$result[r])
rob$result[r] <- sub("Larsen 2005: Ventricular arrhythmia", "Larsen 2005: Arrhythmia", rob$result[r])
rob$result[r] <- sub("Marsch 2011: Mortality (closest to 28 days)", "Marsch 2011: 28-day mortality", rob$result[r], fixed = TRUE)
rob$result[r] <- sub("CURASMUR: Mortality (closest to 28 days)", "CURASMUR: Prehospital mortality", rob$result[r], fixed = TRUE)
overall <- unique(rob[rob$column == "Overall", c("tool", "result", "judgement")])
print(table(overall$tool, overall$judgement))
plot_rob("rob2", "Risk of bias in randomised trials (RoB 2), by result", "rob2")
plot_rob("robins", "Risk of bias in non-randomised studies (ROBINS-I V2), by result", "robins")
