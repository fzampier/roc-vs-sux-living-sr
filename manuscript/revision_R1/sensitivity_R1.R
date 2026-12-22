# Sensitivity analyses added during peer review (R1). Reads the main analysis; writes only to manuscript/revision_R1/output.
# thresholds.csv, baselines.csv: the paper's own models refitted with the functions and seed of analysis/R/rct.R.
# joint.csv: joint arm-level model; baseline and effect from one posterior (post hoc).
# Run from the repo root: Rscript manuscript/revision_R1/sensitivity_R1.R
src <- readLines("analysis/R/rct.R")
eval(parse(text = src[seq_len(grep("^options\\(warn = 1\\)", src) - 1)]))
OUTR <- "manuscript/revision_R1/output"
old <- read.csv("analysis/output/rct_results.csv")
OUTCOMES <- c("first_attempt_success", "mortality", "cardiac_arrest", "severe_hypoxaemia", "any_hypoxaemia", "hypotension",
              "bradycardia_arrhythmia", "aspiration", "failed_intubation_rescue")
THR <- c(5, 10, 20, 30, 50, 70)
harm <- function(o, rd, t) if (o == "first_attempt_success") mean(rd < -t) else mean(rd > t)
rdf <- function(lo, lp) 1000 * (plogis(lp + lo) - plogis(lp))
S <- function(rd) c(rd = median(rd), low = q(rd, 0.025), high = q(rd, 0.975))
thr <- list(); base <- list(); joint <- list(); chk <- list(); jt <- list()
for (o in OUTCOMES) {
  a <- manifest[manifest$analysis == paste0(o, ":primary"), ]
  d <- trial_data(a); k <- as.integer(a$k); mid <- 10 * as.numeric(a$mid)
  e <- fit_model(o, if (a$model == "fixed") "effect_fixed" else paste0("effect_", a$tau_prior, "_k", k), effect_model(a), d)
  b <- fit_model(paste0("b_", o), paste0("baseline_k", k), baseline_model(k), d[d$trt < 0, ])
  lo <- as_draws_df(e$fit)$b_trt; p0 <- as_draws_df(b$fit)$b_Intercept; n <- min(length(lo), length(p0))
  rd <- rdf(paired(lo, n), paired(p0, n)); r <- old[old$analysis == a$analysis, ]
  chk[[o]] <- data.frame(outcome = o, or = exp(median(lo)), or_paper = r$or_median, t(S(rd)), rd_paper = r$rd_per1000_median,
                         harm = harm(o, rd, mid), harm_paper = if (o == OUTCOMES[1]) r$p_rd_lt_mid else r$p_rd_gt_mid)
  thr[[o]] <- data.frame(outcome = o, mid = mid, threshold = THR, p_harm = sapply(THR, function(t) harm(o, rd, t)))
  for (s in d$study[d$trt < 0]) {
    x <- d[d$study == s & d$trt < 0, ]; r1 <- rdf(lo, qlogis(x$events / x$total))
    base[[length(base) + 1]] <- data.frame(outcome = o, setting = s, risk = 1000 * x$events / x$total, t(S(r1)), mid = mid, p_harm = harm(o, r1, mid))
  }
  # joint model: random trial baselines and random effects, symmetric coding, same priors as the two separate models
  jf <- if (k == 1) list(f = bf(events | trials(total) ~ 0 + Intercept + trt), p = c(prior(normal(0, 2.5), class = b, coef = Intercept), prior(normal(0, 1.5), class = b, coef = trt)))
    else list(f = bf(events | trials(total) ~ 0 + Intercept + trt + (1 | study) + (0 + trt | study)),
              p = c(prior(normal(0, 2.5), class = b, coef = Intercept), prior(normal(0, 1.5), class = b, coef = trt),
                    prior(normal(0, 1), class = sd, coef = Intercept, group = study), prior(normal(0, 0.5), class = sd, coef = trt, group = study)))
  key <- paste0("k", k)
  ar <- list(chains = 4, cores = 4, iter = 10000, seed = SEED, refresh = 0, silent = 2, control = list(adapt_delta = 0.999, max_treedepth = 14))
  f <- suppressMessages(if (is.null(jt[[key]])) do.call(brm, c(list(formula = jf$f, data = d, family = binomial(), prior = jf$p, backend = "rstan"), ar)) else
    do.call(update, c(list(jt[[key]], newdata = d, recompile = FALSE), ar)))
  jt[[key]] <- f; x <- as_draws_df(f)
  jr <- 1000 * (plogis(x$b_Intercept + x$b_trt / 2) - plogis(x$b_Intercept - x$b_trt / 2)); np <- nuts_params(f)
  joint[[o]] <- data.frame(outcome = o, or = exp(median(x$b_trt)), or_low = exp(q(x$b_trt, .025)), or_high = exp(q(x$b_trt, .975)), t(S(jr)),
    p_harm = harm(o, jr, mid), divergent = sum(np$Value[np$Parameter == "divergent__"]), rhat = max(rhat(f), na.rm = TRUE))
  cat("done", o, "\n")
}
w <- function(l, f) write.csv(do.call(rbind, l), file.path(OUTR, f), row.names = FALSE)
w(chk, "check_against_paper.csv"); w(thr, "thresholds.csv"); w(base, "baselines.csv"); w(joint, "joint.csv")
