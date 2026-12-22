# Figures from the randomised analyses (analysis/output/rct_results.csv); no model is fitted here.
# - forest_primary.png: first-attempt success, panel A the primary analysis and panel B with the emergency-surgery
#   trials added (sensitivity analysis 1; FGZ 2026-11-09); each trial alone (its own estimate, same priors, tau = 0)
#   and the pooled estimate.
# - forest_secondary.png: per secondary outcome, each trial alone, the pooled primary analysis and sensitivity analyses
#   1 and 9, with a right-hand panel of risk differences per 1,000 against the MID (FGZ 2026-11-09).
# - benefit_harm.png: per outcome, the posterior probability that rocuronium is better or worse than succinylcholine by
#   at least the minimal important difference (MID), or that the difference is smaller than the MID.
#
# Each figure is also written as a vector PDF of the same size (cairo_pdf, as in reporting.R; FGZ 2026-12-03).
#
# Figures 2 to 4 as revised during peer review (R1): labels, axis and markers only; same results file.
# Usage, from the repository root: Rscript manuscript/revision_R1/figures_R1.R

suppressPackageStartupMessages(library(ggplot2))

DATA <- "analysis/data"
OUT <- "analysis/output"
LABELS <- c(curasmur = "CURASMUR", marsch2011 = "Marsch 2011", larsen2005 = "Larsen 2005",
            sluga2005 = "Sluga 2005")
TITLES <- c(first_attempt_success = "First-attempt intubation success", mortality = "28-day mortality",
            cardiac_arrest = "Cardiac arrest", severe_hypoxaemia = "Severe hypoxaemia",
            any_hypoxaemia = "Any hypoxaemia", hypotension = "Hypotension or cardiovascular collapse",
            bradycardia_arrhythmia = "Ventricular arrhythmia (VT/VF)", aspiration = "Aspiration",
            failed_intubation_rescue = "Failed intubation, rescue airway")
PRIMARY <- "first_attempt_success"
SECONDARY <- setdiff(names(TITLES), PRIMARY)
# outcomes where more events is good for rocuronium (an odds ratio above 1 favours it)
BENEFIT <- c("first_attempt_success")
# diverging pair and neutral midpoint (dataviz reference palette: blue <-> red, gray)
BETTER <- "#2a78d6"
TRIVIAL <- "#c9c7c1"
WORSE <- "#e34948"
# side labels of the forest plots: one colour per drug in both figures
ROC <- "#1f5fae"
SUX <- "#9a4a00"

arms <- read.csv(file.path(DATA, "rct_arms.csv"), colClasses = "character")
manifest <- read.csv(file.path(DATA, "analyses.csv"), colClasses = "character")
results <- read.csv(file.path(OUT, "rct_results.csv"))

ci <- function(r) sprintf("%.2f (%.2f to %.2f)", r$or_median, r$or_low, r$or_high)
primary_of <- function(outcome, family = "primary") manifest[manifest$analysis == paste0(outcome, ":", family), ]

SENS_LABELS <- c(sens1 = "Sensitivity 1: adding emergency-surgery trials",
                 sens9 = "Sensitivity 9: CURASMUR alone (no trustworthiness concerns)")

blank <- function(type, label = "") data.frame(type = type, label = label, roc = "", sux = "", n = NA, median = NA,
                                               low = NA, high = NA, text = "", rd_median = NA, rd_low = NA,
                                               rd_high = NA, block = NA)
with_rd <- function(row, r) {
  row$rd_median <- r$rd_per1000_median
  row$rd_low <- r$rd_per1000_low
  row$rd_high <- r$rd_per1000_high
  row
}

# rows for one outcome and analysis: a header, one row per trial, the pooled row when there are two or more trials,
# and one row per sensitivity analysis in sens that was run
forest_rows <- function(outcome, family = "primary", title = NULL, sens = character()) {
  primary <- primary_of(outcome, family)
  pooled <- results[results$analysis == primary$analysis, ]
  studies <- strsplit(primary$studies, ";")[[1]]
  k <- length(studies)
  trials <- do.call(rbind, lapply(studies, function(s) {
    # the trial's own estimate: its one-trial analysis with the primary priors and the counts by randomised group
    own <- manifest[manifest$outcome == outcome & manifest$studies == s & manifest$model == "fixed" &
                      manifest$counts == "itt" & manifest$mu_sd == primary$mu_sd, ]
    r <- if (nrow(own)) results[results$analysis == own$analysis[1], ] else NULL
    a <- arms[arms$study == s & arms$outcome == outcome & arms$counts == "itt", ]
    roc <- a[a$agent == "rocuronium", ]
    sux <- a[a$agent == "succinylcholine", ]
    row <- blank("trial", sprintf("%s (%s, %s mg/kg)", LABELS[[s]], sub("^icu$", "ICU", gsub("_", " ", roc$setting)),
                                  roc$dose_mg_per_kg))
    row$roc <- sprintf("%s/%s", roc$events, roc$total)
    row$sux <- sprintf("%s/%s", sux$events, sux$total)
    row$n <- as.integer(roc$total) + as.integer(sux$total)
    if (!is.null(r)) {
      row$median <- r$or_median
      row$low <- r$or_low
      row$high <- r$or_high
      row$text <- ci(r)
      if (k == 1) row <- with_rd(row, r)  # one trial: the trial is the analysis
    } else {
      row$text <- "no events in either arm"
    }
    row
  }))
  header <- blank("header", if (!is.null(title)) title else
    sprintf("%s (MID %s pp)%s", TITLES[[outcome]], primary$mid, if (k == 1) ", one trial" else ""))
  rows <- rbind(header, trials)
  if (k > 1) {
    row <- blank("pooled", sprintf("Pooled, random effects (τ %.2f, %.2f to %.2f)", pooled$tau_median, pooled$tau_low,
                                   pooled$tau_high))
    row$median <- pooled$or_median
    row$low <- pooled$or_low
    row$high <- pooled$or_high
    row$text <- ci(pooled)
    rows <- rbind(rows, with_rd(row, pooled))
  }
  for (f in sens) {
    r <- results[results$analysis == paste0(outcome, ":", f), ]
    if (!nrow(r)) next
    row <- blank("sens", SENS_LABELS[[f]])
    row$median <- r$or_median
    row$low <- r$or_low
    row$high <- r$or_high
    row$text <- ci(r)
    rows <- rbind(rows, with_rd(row, r))
  }
  rows$mid <- 10 * as.numeric(primary$mid)
  rows
}

# specs: one list(outcome, family, title, sens) per block; rd = TRUE adds the risk-difference panel on the right
forest <- function(specs, file, title, rd = FALSE) {
  outcomes <- unique(vapply(specs, function(x) x$outcome, ""))
  blocks <- lapply(seq_along(specs), function(i) {
    x <- specs[[i]]
    b <- forest_rows(x$outcome, x$family, x$title, if (is.null(x$sens)) character() else x$sens)
    b$block <- i
    if (length(specs) > 1) {
      gap <- blank("gap")
      gap$mid <- NA
      b <- rbind(b, gap)
    }
    b
  })
  rows <- do.call(rbind, blocks)
  if (rows$type[nrow(rows)] == "gap") rows <- rows[-nrow(rows), ]
  rows$y <- rev(seq_len(nrow(rows)))
  head_y <- nrow(rows) + 1.2
  ylim <- c(-0.6, nrow(rows) + 2.7)
  face <- ifelse(rows$type == "trial", "plain", ifelse(rows$type == "sens", "italic", "bold"))
  trial <- rows[rows$type == "trial" & !is.na(rows$median), ]
  diamond <- function(d) do.call(rbind, lapply(seq_len(nrow(d)), function(i) with(d[i, ], data.frame(
    id = i, x = c(low, median, high, median), y = c(y, y + 0.3, y, y - 0.3)))))
  diamonds <- diamond(rows[rows$type == "pooled", ])
  sens_diamonds <- diamond(rows[rows$type == "sens", ])
  good_high <- all(outcomes %in% BENEFIT)
  stopifnot(good_high || !any(outcomes %in% BENEFIT))

  # panels with the same y scale and the same (invisible on the text panels) x-axis height, so rows align
  base <- theme_minimal(base_size = 11) +
    theme(axis.text.y = element_blank(), axis.title.y = element_blank(), panel.grid = element_blank(),
          plot.margin = margin(4, 4, 4, 4))
  hidden_x <- theme(axis.text.x = element_text(colour = NA), axis.title.x = element_text(colour = NA))
  text_panel <- function(x, y, label, face, hjust, colour = "black") {
    ggplot() + annotate("text", x = x, y = y, label = label, fontface = face, hjust = hjust, size = 3.4,
                        colour = colour) +
      scale_x_continuous(limits = c(0, 1), breaks = 0.5) + coord_cartesian(ylim = ylim, expand = FALSE, clip = "off") +
      labs(x = "x") + base + hidden_x
  }
  indent <- ifelse(rows$type == "header", 0, 0.03)
  cols <- if (rd) c(0.69, 0.89) else c(0.68, 0.9)  # the count columns (Fig. 2 headings touched at 0.72; Semler 2026-12-01)
  left <- text_panel(x = c(indent, cols[1], cols[2], rep(cols[1], nrow(rows)), rep(cols[2], nrow(rows))),
                     y = c(rows$y, head_y, head_y, rows$y, rows$y),
                     label = c(rows$label, "Rocuronium", "Succinylcholine", rows$roc, rows$sux),
                     face = c(face, "bold", "bold", rep("plain", 2 * nrow(rows))),
                     hjust = c(rep(0, nrow(rows)), rep(0.5, 2 + 2 * nrow(rows))),
                     colour = c(ifelse(rows$type == "sens", "grey30", "black"), "black", "black",
                                rep("black", 2 * nrow(rows))))
  right <- text_panel(x = 0.05, y = c(rows$y, head_y), label = c(rows$text, "OR (95% CrI)"),
                      face = c(ifelse(rows$type == "pooled", "bold", ifelse(rows$type == "sens", "italic", "plain")),
                               "bold"), hjust = 0,
                      colour = c(ifelse(rows$type == "sens", "grey30", "black"), "black"))
  middle <- ggplot() +
    geom_vline(xintercept = 1, colour = "grey45") +
    geom_linerange(data = trial, aes(y = y, xmin = low, xmax = high), linewidth = 0.6) +
    geom_point(data = trial, aes(x = median, y = y, size = n), shape = 15) +
    scale_size_area(max_size = 4.5, limits = c(0, 1300), guide = "none") +
    annotate("text", x = rep(c(0.93, 1.07), 2), y = rep(c(-0.3, head_y + 0.9), each = 2), size = 3.1, fontface = "bold",
             colour = rep(if (good_high) c(SUX, ROC) else c(ROC, SUX), 2), hjust = rep(c(1, 0), 2),
             label = rep(if (good_high) c("\u2190 Favours sux", "Favours roc \u2192") else
               c("\u2190 Favours roc", "Favours sux \u2192"), 2)) +
    scale_x_log10(breaks = c(0.1, 0.25, 0.5, 1, 2, 4, 10), labels = c("0.1", "0.25", "0.5", "1", "2", "4", "10")) +
    coord_cartesian(xlim = if (good_high) c(0.2, 10) else c(0.1, 10), ylim = ylim, expand = FALSE, clip = "off") +
    labs(x = "Odds ratio (log scale)") + base +
    theme(panel.grid.major.x = element_line(colour = "grey90"))
  if (!is.null(diamonds)) middle <- middle + geom_polygon(data = diamonds, aes(x, y, group = id), fill = "grey20")
  if (!is.null(sens_diamonds)) middle <- middle + geom_polygon(data = sens_diamonds, aes(x, y, group = id),
                                                               fill = "white", colour = "grey30", linewidth = 0.5)
  panels <- list(left, middle, right)
  widths <- c(5.2, 3.8, 2)
  if (rd) {
    est <- rows[!is.na(rows$rd_median), ]
    est$kind <- ifelse(est$type == "sens", "sens", "main")
    span <- do.call(rbind, lapply(split(rows[rows$type != "gap", ], rows$block[rows$type != "gap"]), function(b)
      data.frame(ymin = min(b$y) - 0.4, ymax = max(b$y[b$type != "header"]) + 0.4, mid = b$mid[1])))
    rdp <- ggplot() +
      geom_vline(xintercept = 0, colour = "grey45") +
      geom_segment(data = span, aes(x = -mid, xend = -mid, y = ymin, yend = ymax), linetype = "dashed",
                   colour = "grey55") +
      geom_segment(data = span, aes(x = mid, xend = mid, y = ymin, yend = ymax), linetype = "dashed",
                   colour = "grey55") +
      geom_linerange(data = est, aes(y = y, xmin = rd_low, xmax = rd_high, colour = kind), linewidth = 0.6) +
      geom_point(data = est, aes(x = rd_median, y = y, colour = kind, shape = kind), size = 2.6, fill = "white") +
      scale_colour_manual(values = c(main = "grey15", sens = "grey40"), guide = "none") +
      scale_shape_manual(values = c(main = 18, sens = 23), guide = "none") +
      annotate("text", x = 0, y = head_y, label = "Risk difference per 1,000", fontface = "bold", size = 3.4) +
      annotate("text", x = rep(c(-8, 8), 2), y = rep(c(-0.3, head_y + 0.9), each = 2), size = 3.1, fontface = "bold",
               colour = rep(c(ROC, SUX), 2), hjust = rep(c(1, 0), 2),
               label = rep(c("\u2190 Favours roc", "Favours sux \u2192"), 2)) +
      scale_x_continuous(breaks = c(-200, -100, 0, 100, 200)) +
      coord_cartesian(xlim = c(-220, 220), ylim = ylim, expand = FALSE, clip = "off") +
      labs(x = "Rocuronium minus succinylcholine") + base +
      theme(panel.grid.major.x = element_line(colour = "grey92"))
    panels <- c(panels, list(rdp))
    widths <- c(5.3, 3.0, 1.9, 3.2)
  }

  height <- 1.5 + 0.3 * (nrow(rows) + 4)
  draw <- function() {
    grid::grid.newpage()
    layout <- grid::grid.layout(3, length(panels), widths = grid::unit(widths, "in"),
                                heights = grid::unit(c(0.45, height - 1.35, 0.9), "in"))
    grid::pushViewport(grid::viewport(layout = layout))
    at <- function(r, c) grid::viewport(layout.pos.row = r, layout.pos.col = c)
    grid::grid.text(title, x = 0.01, hjust = 0, gp = grid::gpar(fontsize = 13, fontface = "bold"),
                    vp = grid::viewport(layout.pos.row = 1))
    for (i in seq_along(panels)) print(panels[[i]], vp = at(2, i))
    note <- paste("Trials: each trial alone with the same priors (τ = 0). Pooled: binomial–normal model,",
                  "symmetric coding, μ ~ N(0, 1.5²), τ ~ half-normal(0.5).\nPosterior medians and 95%",
                  "credible intervals; counts by randomised group as each trial analysed them, events/patients; MID, minimal important",
                  "difference. roc, rocuronium; sux, succinylcholine.")
    if (rd) note <- paste0(note, "\nGrey open diamonds: sensitivity analyses. Right panel: risk difference per 1,000",
                           " patients (rocuronium minus succinylcholine), dashed lines at ± the outcome's MID.")
    grid::grid.text(note, x = 0.01, hjust = 0, gp = grid::gpar(fontsize = 8.5, col = "grey30"),
                    vp = grid::viewport(layout.pos.row = 3))
  }
  png(file, width = sum(widths) + 0.4, height = height, units = "in", res = 200, bg = "white")
  draw()
  invisible(dev.off())
  # vector copy for the journal (FGZ 2026-12-03: figures submitted as PDF), same drawing, same size
  grDevices::cairo_pdf(sub("\\.png$", ".pdf", file), width = sum(widths) + 0.4, height = height, bg = "white")
  draw()
  invisible(dev.off())
  file
}

benefit_harm <- function(outcomes, file) {
  d <- do.call(rbind, lapply(outcomes, function(o) {
    a <- primary_of(o)
    r <- results[results$analysis == a$analysis, ]
    up <- r$p_rd_gt_mid
    down <- r$p_rd_lt_mid
    better <- if (o %in% BENEFIT) up else down
    worse <- if (o %in% BENEFIT) down else up
    data.frame(outcome = sprintf("%s (MID %s pp)%s", TITLES[[o]], a$mid, if (o == PRIMARY) ", primary" else ""),
               part = c("better", "trivial", "worse"), p = c(better, 1 - better - worse, worse),
               any = if (o %in% BENEFIT) r$p_or_gt1 else r$p_or_lt1)
  }))
  d$outcome <- factor(d$outcome, levels = rev(unique(d$outcome)))
  d$part <- factor(d$part, levels = c("worse", "trivial", "better"))
  d$label <- ifelse(d$p >= 0.06, sprintf("%.0f%%", 100 * d$p), "")
  d$ink <- ifelse(d$part == "trivial", "grey15", "white")
  pct <- function(p) ifelse(p < 0.01, "<1%", sprintf("%.0f%%", 100 * p))
  wide <- d[d$part == "better", ]
  side <- do.call(rbind, lapply(c("better", "trivial", "worse"), function(z) data.frame(outcome = d$outcome[d$part == z],
    x = c(better = 1.06, trivial = 1.17, worse = 1.28)[[z]], label = pct(d$p[d$part == z]))))
  heads <- data.frame(x = c(1.06, 1.17, 1.28), label = c("Better", "Smaller", "Worse"))
  wide$yy <- as.integer(wide$outcome)
  p <- ggplot(d, aes(y = outcome, x = p, fill = part)) +
    geom_col(width = 0.62, colour = "white", linewidth = 0.6) +
    geom_segment(data = wide, aes(x = any, xend = any, y = yy - 0.41, yend = yy + 0.41), inherit.aes = FALSE,
                 linewidth = 0.9, colour = "black") +
    geom_text(data = side, aes(x = x, y = outcome, label = label), inherit.aes = FALSE, size = 3.3, colour = "grey10") +
    geom_text(data = heads, aes(x = x, y = length(outcomes) + 0.62, label = label), inherit.aes = FALSE, size = 3.3,
              fontface = "bold") +
    coord_cartesian(xlim = c(0, 1.33), clip = "off") +
    scale_fill_manual(values = c(better = BETTER, trivial = TRIVIAL, worse = WORSE),
                      breaks = c("better", "trivial", "worse"),
                      labels = c("Rocuronium better by ≥ MID", "Difference smaller than MID",
                                 "Rocuronium worse by ≥ MID"), name = NULL) +
    scale_x_continuous(breaks = seq(0, 1, 0.25), labels = function(x) paste0(100 * x, "%"), expand = c(0, 0)) +
    labs(x = "Posterior probability (black line: any benefit to its left, any harm to its right)", y = NULL) +  # title and explanation are in the figure legend (journal style)
    theme_minimal(base_size = 11) +
    theme(legend.position = "top", legend.justification = "left", panel.grid = element_blank(),
          axis.text.y = element_text(colour = "grey10", size = 10), plot.title.position = "plot",
          plot.title = element_text(face = "bold"), plot.caption.position = "plot",
          plot.caption = element_text(hjust = 0, colour = "grey30", size = 8.5), plot.margin = margin(8, 22, 8, 8))
  ggsave(file, p, width = 10, height = 5.2, dpi = 200, bg = "white")
  ggsave(sub("\\.png$", ".pdf", file), p, width = 10, height = 5.2, bg = "white", device = grDevices::cairo_pdf)
  file
}

fig <- function(name) file.path("manuscript/revision_R1/figures", name)
cat("wrote", forest(list(
  list(outcome = PRIMARY, family = "primary", title = "A. Primary analysis: prehospital and ICU trials (MID 5 pp)"),
  list(outcome = PRIMARY, family = "sens1",
       title = "B. Sensitivity analysis 1: adding the emergency-surgery trials")),
  fig("forest_primary.png"), "First-attempt intubation success: rocuronium vs succinylcholine"), "\n")
# FGZ 2026-11-09: sensitivity analyses beside the secondary outcomes, with the risk difference against the MID
cat("wrote", forest(lapply(SECONDARY, function(o) list(outcome = o, family = "primary", title = NULL,
                                                      sens = c("sens1", "sens9"))),
                    fig("forest_secondary.png"), "Secondary outcomes: rocuronium vs succinylcholine", rd = TRUE), "\n")
cat("wrote", benefit_harm(c(PRIMARY, SECONDARY), fig("benefit_harm.png")), "\n")
