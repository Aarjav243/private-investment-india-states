# Extra models: (1) Mundlak within/between split, (2) causes lagged two years, (3) joint test of all causes.
# Run from the project folder, after 03_models.R (it re-runs 03 to get the data and helpers).
source("code/03_models.R")   # gives p, d, main, x, wild(), run(), res
xn <- names(x)

# 1. Mundlak: each cause split into its state average ("between") and the yearly gap from it ("within").
# Year effects only; the state average terms take the place of state effects.
m <- main[complete.cases(main[c("invest", xn)]), ]
for (v in xn) {
  m[[paste0(v, "_b")]] <- ave(m[[v]], m$state)
  m[[paste0(v, "_w")]] <- m[[v]] - m[[paste0(v, "_b")]]
}
wv <- paste0(xn, "_w")
bv <- paste0(xn, "_b")
cre <- feols(as.formula(paste("invest ~", paste(c(wv, bv), collapse = " + "), "| year")), m, cluster = ~state)
w <- wild(m$invest, as.matrix(m[c(wv, bv)]), m$state, m$year, fe = data.frame(m$year))
# self-check: in a balanced panel the "within" numbers must equal the two-way fixed effects numbers
fe_main <- res[res$test == "main: 19 states", ]
stopifnot(nrow(m) == 285,
  isTRUE(all.equal(unname(coef(cre)[wv]), unname(fe_main$coef[match(xn, fe_main$variable)]), tolerance = 1e-6)),
  isTRUE(all.equal(unname(coef(cre)), unname(w$table[, 1]), tolerance = 1e-5)))
mund <- data.frame(test = "Mundlak", part = rep(c("within", "between"), each = length(xn)),
  variable = xn, cause = unname(x), n = nobs(cre), coef = coef(cre)[c(wv, bv)],
  se = se(cre)[c(wv, bv)], p_clustered = pvalue(cre)[c(wv, bv)], p_wild = w$table[, 3])

# 2. Causes lagged two years (outcome years 2006-07 to 2019-20).
lag2 <- p[c("state", "year", xn)]
lag2$year <- lag2$year + 2
d2 <- merge(p[c("state", "year", "main19", "invest")], lag2, by = c("state", "year"))
two <- run("check: 2-year lag", "invest", d2[d2$main19, ])

# 3. Joint test: are the nine causes together zero? (clustered Wald test; with 19 states, read loosely)
joint <- function(name, data) {
  mod <- feols(as.formula(paste("invest ~", paste(xn, collapse = " + "), "| state + year")), data, cluster = ~state)
  jt <- wald(mod, keep = paste0("^(", paste(xn, collapse = "|"), ")$"), print = FALSE)
  data.frame(test = name, F = jt$stat, p = jt$p, df1 = jt$df1, df2 = jt$df2)
}
jt <- rbind(joint("main: 19 states", main), joint("check: 2-year lag", d2[d2$main19, ]),
  data.frame(test = "Mundlak: all between terms", F = NA, p = NA, df1 = NA, df2 = NA))
bt <- wald(cre, keep = paste0("_b$"), print = FALSE)
jt[3, c("F", "p", "df1", "df2")] <- c(bt$stat, bt$p, bt$df1, bt$df2)

out <- rbind(mund, data.frame(test = two$test, part = "within", variable = two$variable, cause = two$cause,
  n = two$n, coef = two$coef, se = two$se, p_clustered = two$p_clustered, p_wild = two$p_wild))
write.csv(out, "results/mundlak_results.csv", row.names = FALSE)
write.csv(jt, "results/joint_tests.csv", row.names = FALSE)

for (t in unique(paste(out$test, out$part))) {
  r <- out[paste(out$test, out$part) == t, ]
  cat("\n==", t, "| data points", r$n[1], "\n")
  print(data.frame(variable = r$variable, coef = signif(r$coef, 3), p_clustered = round(r$p_clustered, 3),
    p_wild = round(r$p_wild, 3)), row.names = FALSE)
}
cat("\n== joint tests\n")
print(jt, row.names = FALSE, digits = 3)
