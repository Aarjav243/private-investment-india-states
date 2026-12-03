# Demo for class: runs the main model live and shows the results.
# Run from the project folder (in RStudio: Session > Set Working Directory > To Project/Source File location's parent).
# Needs the panel made by 01_cmie.R and 02_panel.R, and results/fe_results.csv from 03_models.R.
suppressMessages(library(fixest))

# 1. The data: 19 major states, private investment completed (% of GSDP)
p <- read.csv(file.path(Sys.getenv("USERPROFILE", Sys.getenv("HOME")), "cmie_data", "panel.csv"))
x <- c(capex = "Government capital spending (% GSDP)", deficit = "Fiscal deficit (% GSDP)",
  credit = "Bank credit (% GSDP)", size = "Economy size (log real GSDP)",
  growth = "Economy growth (%)", power = "Power per person (log)",
  road = "Road density (log)", wage = "Factory pay per person (log)",
  prod = "Factory value added per person (log)")
lag <- p[c("state", "year", names(x))]
lag$year <- lag$year + 1                      # causes from last year explain this year's investment
d <- merge(p[p$main19, c("state", "year", "invest")], lag, by = c("state", "year"))
cat("Data points:", nrow(d), "| states:", length(unique(d$state)), "| years:",
  min(d$year), "to", max(d$year), "\n\n")
print(summary(d[c("invest", names(x))]))

# 2. The main model: two-way fixed effects (state and year), standard errors clustered by state
m <- feols(as.formula(paste("invest ~", paste(names(x), collapse = " + "), "| state + year")),
  d, cluster = ~state)
etable(m, dict = x)

# 3. Ranking of the causes (wild bootstrap p-values saved by 03_models.R, 9,999 draws)
r <- read.csv("results/fe_results.csv")
r <- r[r$test == "main: 19 states", ]
stopifnot(isTRUE(all.equal(r$coef, unname(coef(m)[r$variable]), tolerance = 1e-6)))  # saved = live
cat("\nRanking (effect = change in investment, % GSDP, for a 1 SD change in the cause)\n")
print(data.frame(rank = r$rank, cause = r$cause, effect = round(r$effect, 3),
  p_wild = round(r$p_wild, 3), significant_5pct = ifelse(r$p_wild < 0.05, "yes", "")), row.names = FALSE)

# 4. Charts
avg <- aggregate(invest ~ year, p[p$main19, ], mean)
plot(avg$year, avg$invest, type = "b", pch = 19, xlab = "Year (2004 = 2004-05)",
  ylab = "Private investment completed (% GSDP)", main = "Average across 19 states")
coefplot(m, dict = x, main = "Effect of each cause (95% clustered intervals)")
