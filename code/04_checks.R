# Backup checks: (1) extreme values, (2) System GMM. Run from the project folder, after 03_models.R.
source("code/03_models.R")   # gives d, main, x, run()
suppressMessages(library(plm))

# 1a. Drop one state at a time.
loo <- do.call(rbind, lapply(sort(unique(main$state)), function(s)
  run(paste("without", s), "invest", main[main$state != s, ])))
stopifnot(length(unique(loo$test)) == 19, all(loo$n == 270))
# 1b. Cap the biggest investment values.
cap <- do.call(rbind, lapply(c(0.99, 0.95), function(q) {
  m <- main
  m$invest <- pmin(m$invest, quantile(m$invest, q))
  run(paste("investment capped at percentile", 100 * q), "invest", m)
}))
write.csv(rbind(loo, cap), "results/outlier_results.csv", row.names = FALSE)

cat("\n== drop one state at a time (19 runs)\n")
for (v in names(x)) {
  r <- loo[loo$variable == v, ]
  cat(sprintf("%-8s coef %7.3f to %7.3f | wild p %.3f to %.3f | below 0.05 in %2d | rank %d to %d\n", v,
    min(r$coef), max(r$coef), min(r$p_wild), max(r$p_wild), sum(r$p_wild < 0.05),
    min(r$rank), max(r$rank)))
}
cat("\nStates whose removal pushes value added per person above 0.05:",
  sub("without ", "", loo$test[loo$variable == "prod" & loo$p_wild >= 0.05]), sep = "\n  ")
for (t in unique(cap$test)) {
  cat("\n==", t, "\n")
  print(cap[cap$test == t, c("rank", "variable", "coef", "effect", "p_wild")], row.names = FALSE, digits = 3)
}

# 2. System GMM. Year effects are removed first by subtracting each year's average, which keeps
# the number of instruments below the number of states (19).
g <- merge(p[p$main19, c("state", "year", "invest")],
  main[c("state", "year", names(x))], by = c("state", "year"), all.x = TRUE)
for (v in c("invest", names(x))) g[[v]] <- g[[v]] - ave(g[[v]], g$year, FUN = function(z) mean(z, na.rm = TRUE))
g <- pdata.frame(g, index = c("state", "year"))
rhs <- paste(c("lag(invest, 1)", names(x)), collapse = " + ")
gmm <- list()
for (lags in c("2:2", "2:3", "2:4")) {
  f <- as.formula(paste("invest ~", rhs, "| lag(invest,", lags, ")"))
  m <- pgmm(f, data = g, effect = "individual", model = "twosteps", transformation = "ld", collapse = TRUE)
  s <- summary(m, robust = TRUE)
  n_inst <- ncol(m$W[[1]])
  co <- s$coefficients
  gmm[[lags]] <- data.frame(instrument_lags = lags, variable = rownames(co), coef = co[, 1], p = co[, 4],
    instruments = n_inst, states = 19, hansen_p = s$sargan$p.value,
    ar1_p = s$m1$p.value, ar2_p = s$m2$p.value)
  cat("\n== System GMM, lags", lags, "| instruments", n_inst, "| Hansen p", round(s$sargan$p.value, 3),
    "| AR1 p", round(s$m1$p.value, 3), "| AR2 p", round(s$m2$p.value, 3), "\n")
  print(signif(co[, c(1, 2, 4)], 3))
}
gmm <- do.call(rbind, gmm)
write.csv(gmm, "results/gmm_results.csv", row.names = FALSE)
cat("\nrows used per state:", paste(range(sapply(m$model, nrow)), collapse = " to "), "\n")
