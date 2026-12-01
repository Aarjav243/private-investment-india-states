# Checks on the final panel. Run from the project folder, after 02_panel.R.
p <- read.csv(file.path(Sys.getenv("USERPROFILE", Sys.getenv("HOME")), "cmie_data", "panel.csv"))
m <- p[p$main19, ]
at <- function(s, y, v) m[m$state == s & m$year == y, v]
x <- c("capex", "deficit", "credit", "size", "growth", "power", "road", "wage", "prod")
used <- m[m$year <= 2018, x]  # causes are lagged one year, so 2004-2018 are used
stopifnot(
  nrow(m) == 19 * 16, !anyDuplicated(p[c("state", "year")]),
  length(unique(p$state)) == 30,
  !anyNA(used), all(sapply(used, function(v) all(is.finite(v)))),
  !anyNA(m$invest), !anyNA(m$factory),
  # values traced by hand to the source files
  at("Bihar", 2004, "capex_cr") == 1205,
  at("Andhra Pradesh", 2014, "capex_cr") > 11405,          # Telangana added
  at("Gujarat", 2004, "gsdp_old") == 20337300,
  at("Andhra Pradesh", 2004, "gsdp_old") == 13476688 + 8994628,
  abs(at("Andhra Pradesh", 2004, "area") - 275000) < 5000,
  at("Andhra Pradesh", 2014, "ap_weight") > 0.5, at("Andhra Pradesh", 2014, "ap_weight") < 0.65,
  all(m$splice > 0.8 & m$splice < 1.35),
  all(m$invest >= 0 & m$invest < 60),
  all(abs(m$growth[m$year <= 2018]) < 35)
)
cat("Panel checks passed:", nrow(p), "rows,", length(unique(p$state)), "places\n")
