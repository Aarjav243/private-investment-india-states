# What drives private investment in Indian states?
# Part 1: our original model on all 19 states. Part 2: the same model on two clusters of states.
# Run: setwd() to the project folder, then source("code/demo.R")
# Strict p = wild cluster bootstrap by state (9,999 draws). * = significant at 10%, ** = at 5%.
suppressMessages(library(fixest))
suppressWarnings(invisible(capture.output(source("code/03_models.R"))))   # our original code: builds the data (main) and the strict test wild()

causes <- c("capex", "deficit", "credit", "size", "growth", "power", "road", "wage", "prod")
model <- invest ~ capex + deficit + credit + size + growth + power + road + wage + prod | state + year
data19 <- main[complete.cases(main[c("invest", causes)]), ]

results <- function(data) {
  fit <- feols(model, data = data, cluster = ~state)            # state and year fixed effects, errors clustered by state
  p <- wild(data$invest, as.matrix(data[causes]), data$state, data$year)$table[, 3]
  cat(length(unique(data$state)), "states,", nobs(fit), "data points\n")
  print(data.frame(factor = x[causes], coef = round(coef(fit)[causes], 3), std_error = round(se(fit)[causes], 3),
    strict_p = round(p, 3), sig = ifelse(p < 0.05, "**", ifelse(p < 0.10, "*", ""))), row.names = FALSE)
}

cat("\n========== PART 1: ORIGINAL MODEL, ALL 19 STATES ==========\n")
results(data19)

cat("\n========== PART 2: CLUSTERS BY SIZE AND REGION ==========\n")
cat("Only 4 states per cluster, so the p-values are rough: a first look, not proof.\n")
cluster1 <- c("Gujarat", "Maharashtra", "Karnataka", "Tamil Nadu")
cluster2 <- c("Rajasthan", "Uttar Pradesh", "Andhra Pradesh", "Odisha")   # Andhra Pradesh includes Telangana

cat("\n--- Cluster 1: Gujarat, Maharashtra, Karnataka, Tamil Nadu\n")
results(data19[data19$state %in% cluster1, ])

cat("\n--- Cluster 2: Rajasthan, Uttar Pradesh, Andhra Pradesh (with Telangana), Odisha\n")
results(data19[data19$state %in% cluster2, ])
