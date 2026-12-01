# CMIE private completed projects -> 30 places x 16 years (Rs million).
# main19 marks the 19 major states. Data stays outside OneDrive (licensed).
dir <- file.path(Sys.getenv("USERPROFILE", Sys.getenv("HOME")), "cmie_data")
main <- c("Andhra Pradesh", "Assam", "Bihar", "Chhattisgarh", "Gujarat", "Haryana",
  "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra",
  "Odisha", "Punjab", "Rajasthan", "Tamil Nadu", "Uttar Pradesh", "Uttarakhand", "West Bengal")
extra <- c("Arunachal Pradesh", "Goa", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Sikkim",
  "Tripura", "Delhi", "Puducherry", "Jammu and Kashmir")

raw <- read.csv(file.path(dir, "capex_private_completed_2004_2020.csv"), fileEncoding = "UTF-8-BOM")
raw$completed_rs_million[is.na(raw$completed_rs_million)] <- 0  # blank = no project completed
raw$state[raw$state == "Telangana"] <- "Andhra Pradesh"
raw$state[raw$state == "NCT of Delhi"] <- "Delhi"
raw$state[raw$state == "Jammu & Kashmir"] <- "Jammu and Kashmir"
kept <- raw[raw$state %in% c(main, extra), ]                    # drops "Multi States" etc.
panel <- aggregate(completed_rs_million ~ state + year, data = kept, FUN = sum)
panel <- panel[order(panel$state, panel$year), ]
panel$main19 <- panel$state %in% main

m <- panel[panel$main19, ]
zeros <- m[m$completed_rs_million == 0, c("state", "year")]
share <- sum(m$completed_rs_million) / sum(raw$completed_rs_million)
stopifnot(
  nrow(panel) == 30 * 16,
  setequal(panel$state, c(main, extra)),
  !anyDuplicated(panel[c("state", "year")]),
  isTRUE(all.equal(sum(panel$completed_rs_million), sum(kept$completed_rs_million))),
  identical(paste(zeros$state, zeros$year),
    c("Assam 2005-06", "Assam 2019-20", "Bihar 2004-05", "Bihar 2009-10")),
  round(100 * share, 1) == 87.8
)
write.csv(panel, file.path(dir, "panel_cmie.csv"), row.names = FALSE)
cat("OK:", nrow(panel), "rows; 19-state zeros", nrow(zeros), "; 19-state share",
  round(100 * share, 1), "%\n")
