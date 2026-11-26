# Reporting figures (plan docs/superpowers/plans/2026-11-09-reporting.md). Draws only: every count, label and
# caption comes from analysis/output/prisma.gv, rob_plot.csv and rob_captions.csv (python3 scripts/reporting.py all).
# Run from the repo root: Rscript analysis/R/reporting.R
suppressPackageStartupMessages({
  library(DiagrammeR)
  library(DiagrammeRsvg)
  library(rsvg)
  library(ggplot2)
})

output <- "analysis/output"
figures <- file.path(output, "figures")
dir.create(figures, showWarnings = FALSE)

# PRISMA 2020 flow diagram
gv <- paste(readLines(file.path(output, "prisma.gv"), encoding = "UTF-8"), collapse = "\n")
svg <- DiagrammeRsvg::export_svg(DiagrammeR::grViz(gv, engine = "neato"))
writeLines(svg, file.path(figures, "prisma.svg"), useBytes = TRUE)
rsvg::rsvg_pdf(charToRaw(svg), file.path(figures, "prisma.pdf"))
rsvg::rsvg_png(charToRaw(svg), file.path(figures, "prisma.png"), width = 2400)

# Risk of bias: one row per result, domains then overall
rob <- read.csv(file.path(output, "rob_plot.csv"), stringsAsFactors = FALSE, encoding = "UTF-8")
captions <- read.csv(file.path(output, "rob_captions.csv"), stringsAsFactors = FALSE, encoding = "UTF-8")
not_assessed <- "Not assessed (Critical at triage)"
colours <- c("Low" = "#4d9a5b", "Some concerns" = "#e8b931", "Moderate" = "#e8b931", "Serious" = "#e0782f",
             "High" = "#c03a2b", "Critical" = "#7b1d1d", "Proceed" = "#9e9e9e")

plot_rob <- function(tool, title, file) {
  d <- rob[rob$tool == tool, ]
  d$result <- factor(d$result, levels = rev(unique(d$result)))
  d$group <- factor(d$group, levels = unique(d$group))
  d$column <- factor(d$column, levels = unique(d$column))
  rated <- d[d$judgement != not_assessed, ]
  dashed <- d[d$judgement == not_assessed, ]
  dashed$mark <- rep("\u2013", nrow(dashed))
  levels_used <- intersect(names(colours), unique(rated$judgement))
  g <- ggplot(d, aes(column, result)) +
    geom_tile(fill = "white", colour = "grey85") +
    geom_point(data = rated, aes(colour = judgement), size = 4.2) +
    geom_text(data = dashed, aes(label = mark), colour = "grey40", size = 4) +
    scale_colour_manual(values = colours[levels_used], breaks = levels_used, name = NULL) +
    scale_x_discrete(position = "top") +
    facet_wrap(vars(group), ncol = 1, scales = "free_y", space = "free_y") +
    labs(x = NULL, y = NULL, title = title,
         caption = paste(captions$line[captions$tool == tool], collapse = "\n")) +
    theme_minimal(base_size = 9) +
    theme(panel.grid = element_blank(), legend.position = "bottom",
          strip.text = element_text(hjust = 0, face = "bold", size = 9), panel.spacing.y = unit(0.8, "lines"),
          plot.caption = element_text(hjust = 0, size = 7.5), plot.caption.position = "plot",
          plot.title.position = "plot")
  height <- 1.6 + 0.24 * length(levels(d$result)) + 0.3 * length(levels(d$group)) + 0.14 * sum(captions$tool == tool)
  ggsave(file.path(figures, paste0(file, ".png")), g, width = 8, height = height, dpi = 300, bg = "white")
  ggsave(file.path(figures, paste0(file, ".pdf")), g, width = 8, height = height, bg = "white",
         device = grDevices::cairo_pdf)
}

plot_rob("rob2", "Risk of bias in randomised trials (RoB 2), by result", "rob2")
plot_rob("robins", "Risk of bias in non-randomised studies (ROBINS-I V2), by result", "robins")
cat("wrote prisma.svg/.pdf/.png, rob2.png/.pdf, robins.png/.pdf in", figures, "\n")
