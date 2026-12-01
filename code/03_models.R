# Two-way fixed effects, causes lagged one year, ranked; wild cluster bootstrap by state.
# Run from the project folder, after 02_panel.R.
suppressMessages(library(fixest))
p <- read.csv(file.path(Sys.getenv("USERPROFILE", Sys.getenv("HOME")), "cmie_data", "panel.csv"))
x <- c(capex = "Government capital spending (% GSDP)", deficit = "Fiscal deficit (% GSDP)",
  credit = "Bank credit (% GSDP)", size = "Economy size (log real GSDP)",
  growth = "Economy growth (%)", power = "Power per person (log)",
  road = "Road density (log)", wage = "Factory pay per person (log)",
  prod = "Factory value added per person (log)")
lag <- p[c("state", "year", names(x))]
lag$year <- lag$year + 1
d <- merge(p[c("state", "year", "main19", "invest", "loginvest", "factory")], lag,
  by = c("state", "year"))

# Wild cluster bootstrap p-values (null imposed, Webb weights), on fixed-effect-demeaned data.
wild <- function(y, X, state, year, B = 9999) {
  fe <- data.frame(state, year)
  Z <- demean(cbind(y, X), fe, tol = 1e-10)
  yd <- Z[, 1]
  Xd <- Z[, -1, drop = FALSE]
  A <- solve(crossprod(Xd), t(Xd))
  b <- drop(A %*% yd)
  g <- as.integer(factor(state))
  tstat <- function(Y, j) {                       # one column of Y per sample
    B_all <- A %*% Y
    S <- rowsum(A[j, ] * (Y - Xd %*% B_all), g)   # cluster scores
    list(b = B_all[j, ], se = sqrt(colSums(S^2)))
  }
  set.seed(1)
  draws <- c(-sqrt(1.5), -1, -sqrt(0.5), sqrt(0.5), 1, sqrt(1.5))
  W <- matrix(sample(draws, max(g) * B, TRUE), max(g))
  out <- sapply(seq_along(b), function(j) {
    obs <- tstat(matrix(yd), j)
    fit <- Xd[, -j, drop = FALSE] %*% qr.solve(Xd[, -j, drop = FALSE], yd)
    Ys <- drop(fit) + drop(yd - fit) * W[g, ]
    s <- tstat(demean(Ys, fe, tol = 1e-8), j)
    c(b = b[j], se = obs$se, p = mean(abs(s$b / s$se) >= abs(obs$b / obs$se)))
  })
  list(table = t(out), sdx = apply(Xd, 2, sd), sdy = sd(yd))
}

run <- function(name, outcome, data) {
  data <- data[complete.cases(data[c(outcome, names(x))]), ]
  f <- as.formula(paste(outcome, "~", paste(names(x), collapse = " + "), "| state + year"))
  m <- feols(f, data, cluster = ~state)
  w <- wild(data[[outcome]], as.matrix(data[names(x)]), data$state, data$year)
  # self-check: own estimates match fixest (standard errors differ only by one small-sample factor)
  ratio <- se(m)[names(x)] / w$table[, 2]
  stopifnot(isTRUE(all.equal(unname(coef(m)[names(x)]), unname(w$table[, 1]), tolerance = 1e-5)),
    diff(range(ratio)) < 1e-4, ratio > 0.95, ratio < 1.15)
  r <- data.frame(test = name, variable = names(x), cause = unname(x), n = nobs(m),
    states = length(unique(data$state)), coef = coef(m)[names(x)], se = se(m)[names(x)],
    p_clustered = pvalue(m)[names(x)], p_wild = w$table[, 3],
    effect = coef(m)[names(x)] * w$sdx, effect_sd = coef(m)[names(x)] * w$sdx / w$sdy)
  r <- r[order(-abs(r$effect)), ]
  r$rank <- seq_len(nrow(r))
  r
}

main <- d[d$main19, ]
res <- rbind(run("main: 19 states", "invest", main),
  run("check: log investment", "loginvest", main),
  run("check: 30 places", "invest", d),
  run("check: factory (RBI Table 130)", "factory", main))
stopifnot(res$n[res$test == "main: 19 states"] == 285)
dir.create("results", showWarnings = FALSE)
write.csv(res, "results/fe_results.csv", row.names = FALSE)
for (t in unique(res$test)) {
  r <- res[res$test == t, ]
  cat("\n==", t, "| data points", r$n[1], "| states", r$states[1], "\n")
  print(data.frame(rank = r$rank, variable = r$variable, coef = signif(r$coef, 3),
    effect = round(r$effect, 3), effect_sd = round(r$effect_sd, 3),
    p_clustered = round(r$p_clustered, 3), p_wild = round(r$p_wild, 3)), row.names = FALSE)
}
