# Randomised analyses (protocol v1.1, Data synthesis; plan docs/superpowers/plans/2026-10-25-synthesis.md).
# Fits every Bayesian row of analysis/data/analyses.csv with status run and writes analysis/output/rct_results.csv,
# rct_illustrative.csv, rct_diagnostics.csv and session_info.txt.
#
# Binomial-normal model on arm counts, symmetric coding (FGZ 2026-10-30): for trial i,
#   logit(p_SUX) = alpha_i - theta_i / 2,  logit(p_ROC) = alpha_i + theta_i / 2,  theta_i ~ N(mu, tau^2),
# so alpha_i is the midpoint of the two arms and a trial with no events in either arm leaves the odds ratio at 1.
# Priors: alpha_i ~ N(0, 2.5^2), mu ~ N(0, mu_sd^2), tau ~ half-normal(scale) or Turner's log-normal on tau^2.
# One trial: theta = mu (tau = 0, ruling 5). Baseline risk: binomial-normal model of the same trials'
# succinylcholine arms, p0 = expit(mean logit risk) (rulings 6 and 7).
#
# Usage, from the repository root: Rscript analysis/R/rct.R [analysis ...]   (no names: every row with status run)

suppressPackageStartupMessages(library(brms))

DATA <- "analysis/data"
OUT <- "analysis/output"
SEED <- 20261025
CHAINS <- 4
# first attempt, then adapt_delta raised, then the iterations (half warm-up each time)
ATTEMPTS <- list(c(adapt_delta = 0.99, iter = 4000), c(adapt_delta = 0.999, iter = 4000),
                 c(adapt_delta = 0.999, iter = 8000))
ILLUSTRATIVE_P0 <- c(0.001, 0.01, 0.05)

arms <- read.csv(file.path(DATA, "rct_arms.csv"), colClasses = "character")
manifest <- read.csv(file.path(DATA, "analyses.csv"), colClasses = "character")
turner <- read.csv(file.path(DATA, "turner_priors.csv"), colClasses = "character")

# one row per arm; trt = +1/2 for rocuronium and -1/2 for succinylcholine, arms found by their agent
trial_data <- function(a) {
  studies <- strsplit(a$studies, ";")[[1]]
  counts <- strsplit(a$counts, ";")[[1]]
  stopifnot(length(studies) == as.integer(a$k), length(counts) == length(studies), a$baseline_studies == a$studies)
  do.call(rbind, lapply(seq_along(studies), function(i) {
    s <- arms[arms$study == studies[i] & arms$outcome == a$outcome & arms$counts == counts[i], ]
    stopifnot(nrow(s) == 2, sort(s$agent) == c("rocuronium", "succinylcholine"))
    data.frame(study = studies[i], trt = ifelse(s$agent == "rocuronium", 0.5, -0.5),
               events = as.integer(s$events), total = as.integer(s$total))
  }))
}

effect_model <- function(a) {
  sv <- stanvar(as.numeric(a$mu_sd), "mu_sd")
  if (a$model == "fixed") {
    return(list(formula = bf(events | trials(total) ~ 0 + Intercept + trt), stanvars = sv,
                prior = c(prior(normal(0, 2.5), class = b, coef = Intercept),
                          prior(normal(0, mu_sd), class = b, coef = trt))))
  }
  prior <- c(prior(normal(0, 2.5), class = b), prior(normal(0, mu_sd), class = b, coef = trt))
  if (a$tau_prior == "half_normal") {
    sv <- sv + stanvar(as.numeric(a$tau_scale), "tau_scale")
    prior <- c(prior, prior(normal(0, tau_scale), class = sd))
  } else {
    # Turner: log(tau^2) ~ N(m, s^2), so log(tau) ~ N(m / 2, (s / 2)^2)
    t <- turner[turner$outcome == a$outcome, ]
    stopifnot(a$tau_prior == "turner", nrow(t) == 1)
    sv <- sv + stanvar(as.numeric(t$log_tau2_mean) / 2, "tau_m") + stanvar(as.numeric(t$log_tau2_sd) / 2, "tau_s")
    prior <- c(prior, prior(lognormal(tau_m, tau_s), class = sd))
  }
  list(formula = bf(events | trials(total) ~ 0 + study + trt + (0 + trt | study)), prior = prior, stanvars = sv)
}

baseline_model <- function(k) {
  if (k == 1) {
    return(list(formula = bf(events | trials(total) ~ 0 + Intercept), stanvars = NULL,
                prior = prior(normal(0, 2.5), class = b, coef = Intercept)))
  }
  list(formula = bf(events | trials(total) ~ 0 + Intercept + (1 | study)), stanvars = NULL,
       prior = c(prior(normal(0, 2.5), class = b, coef = Intercept), prior(normal(0, 1), class = sd)))
}

diagnostics <- list()
templates <- list()

# compiled once per template key and reused with update(); every attempt is recorded
fit_model <- function(name, key, m, d) {
  for (i in seq_along(ATTEMPTS)) {
    s <- ATTEMPTS[[i]]
    args <- list(newdata = d, prior = m$prior, stanvars = m$stanvars, chains = CHAINS, cores = CHAINS,
                 iter = s[["iter"]], warmup = s[["iter"]] / 2, seed = SEED, refresh = 0,
                 control = list(adapt_delta = s[["adapt_delta"]], max_treedepth = 12))
    start <- Sys.time()
    if (is.null(templates[[key]])) {
      fit <- suppressMessages(do.call(brm, c(list(formula = m$formula, data = d, family = binomial(),
                                                  backend = "rstan", silent = 2), args[-1])))
      templates[[key]] <<- fit
    } else {
      # brms recompiles by itself if the Stan code differs; the prior values are data (stanvars), not code
      fit <- suppressMessages(do.call(update, c(list(templates[[key]], silent = 2), args)))
    }
    np <- nuts_params(fit)
    summ <- posterior::summarise_draws(posterior::subset_draws(as_draws_df(fit), variable = c("lp__", "lprior"),
                                                               exclude = TRUE), "rhat", "ess_bulk", "ess_tail")
    row <- data.frame(fit = name, attempt = i - 1, adapt_delta = s[["adapt_delta"]], iter = s[["iter"]],
                      divergent = sum(np$Value[np$Parameter == "divergent__"]), max_rhat = max(summ$rhat),
                      min_ess_bulk = min(summ$ess_bulk), min_ess_tail = min(summ$ess_tail),
                      seconds = round(as.numeric(difftime(Sys.time(), start, units = "secs")), 1))
    row$accepted <- row$divergent == 0 && row$max_rhat <= 1.01 && row$min_ess_bulk >= 1000 && row$min_ess_tail >= 1000
    diagnostics[[length(diagnostics) + 1]] <<- row
    if (row$accepted || i == length(ATTEMPTS)) return(list(fit = fit, accepted = row$accepted))
  }
}

q <- function(x, p) unname(quantile(x, p))

# draws of the two models paired by index; when their lengths differ, the longer is thinned evenly
paired <- function(x, n) x[round(seq(1, length(x), length.out = n))]

absolute <- function(log_or, logit_p0, mid) {
  rd <- 1000 * (plogis(logit_p0 + log_or) - plogis(logit_p0))
  c(rd_per1000_median = median(rd), rd_per1000_low = q(rd, 0.025), rd_per1000_high = q(rd, 0.975),
    p_rd_gt_mid = mean(rd > 10 * mid), p_rd_lt_mid = mean(rd < -10 * mid))
}

options(warn = 1)
wanted <- commandArgs(trailingOnly = TRUE)
rows <- manifest[manifest$status == "run" & manifest$model %in% c("fixed", "random"), ]
if (length(wanted)) {
  stopifnot(all(wanted %in% rows$analysis))
  rows <- rows[rows$analysis %in% wanted, ]
}
# before any fit: every Turner analysis needs its outcome's mapping (ruling 9)
unmapped <- rows$analysis[rows$tau_prior == "turner" & !rows$outcome %in% turner$outcome]
if (length(unmapped)) stop("no Turner prior for: ", paste(unmapped, collapse = ", "))

baselines <- list()
results <- list()
illustrative <- list()
for (r in seq_len(nrow(rows))) {
  a <- rows[r, ]
  d <- trial_data(a)
  k <- as.integer(a$k)
  m <- effect_model(a)
  key <- if (a$model == "fixed") "effect_fixed" else paste0("effect_", a$tau_prior, "_k", k)
  e <- fit_model(a$analysis, key, m, d)
  log_or <- as_draws_df(e$fit)$b_trt

  # the baseline model depends only on the succinylcholine arms, so analyses with the same arms share one fit
  sux <- d[d$trt < 0, ]
  bname <- paste0("baseline:", a$outcome, ":", paste(sux$study, sux$events, sux$total, sep = "_", collapse = ";"))
  if (is.null(baselines[[bname]])) {
    b <- fit_model(bname, paste0("baseline_k", k), baseline_model(k), sux)
    baselines[[bname]] <- list(draws = as_draws_df(b$fit)$b_Intercept, accepted = b$accepted)
  }
  b <- baselines[[bname]]
  n <- min(length(log_or), length(b$draws))
  lo <- paired(log_or, n)
  p0 <- paired(b$draws, n)

  tau <- if (a$model == "random") as_draws_df(e$fit)$sd_study__trt else NA
  results[[r]] <- data.frame(
    analysis = a$analysis, model = a$model, k = k,
    or_median = exp(median(log_or)), or_low = exp(q(log_or, 0.025)), or_high = exp(q(log_or, 0.975)),
    p_or_gt1 = mean(log_or > 0), p_or_lt1 = mean(log_or < 0),
    t(absolute(lo, p0, as.numeric(a$mid))),
    tau_median = if (a$model == "random") median(tau) else NA,
    tau_low = if (a$model == "random") q(tau, 0.025) else NA,
    tau_high = if (a$model == "random") q(tau, 0.975) else NA,
    p0_median = plogis(median(b$draws)), baseline_fit = bname,
    accepted = e$accepted && b$accepted)
  if (a$illustrative == "yes") {
    for (p in ILLUSTRATIVE_P0) {
      illustrative[[length(illustrative) + 1]] <- data.frame(analysis = a$analysis, p0 = p,
                                                             t(absolute(log_or, qlogis(p), as.numeric(a$mid))))
    }
  }
  cat(sprintf("%-45s OR %.2f (%.2f to %.2f)  accepted %s\n", a$analysis, results[[r]]$or_median,
              results[[r]]$or_low, results[[r]]$or_high, results[[r]]$accepted))
}

dir.create(OUT, showWarnings = FALSE, recursive = TRUE)
write.csv(do.call(rbind, results), file.path(OUT, "rct_results.csv"), row.names = FALSE)
write.csv(if (length(illustrative)) do.call(rbind, illustrative) else
            data.frame(analysis = character(), p0 = numeric(), rd_per1000_median = numeric(),
                       rd_per1000_low = numeric(), rd_per1000_high = numeric(), p_rd_gt_mid = numeric(),
                       p_rd_lt_mid = numeric()),
          file.path(OUT, "rct_illustrative.csv"), row.names = FALSE)
write.csv(do.call(rbind, diagnostics), file.path(OUT, "rct_diagnostics.csv"), row.names = FALSE)
writeLines(capture.output(sessionInfo()), file.path(OUT, "session_info.txt"))
