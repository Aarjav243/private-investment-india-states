# Builds the state x year panel (2004-05 to 2019-20) from the RBI files and CMIE.
# Run from the project folder, after 01_cmie.R. "year" is the first year: 2004 = 2004-05.
suppressMessages(library(readxl))
rbi <- "data/rbi"
dir <- file.path(Sys.getenv("USERPROFILE", Sys.getenv("HOME")), "cmie_data")
years <- 2004:2019
cm <- read.csv(file.path(dir, "panel_cmie.csv"))
cm$year <- as.integer(substr(cm$year, 1, 4))
places <- unique(cm$state)
known <- c(places, "Telangana")

clean <- function(x) {
  x <- gsub("&", "and", x)
  x <- trimws(gsub(" +", " ", gsub("[^A-Za-z ]", "", x)))
  x <- sub("^NCT (of )?", "", x)
  x[x == "Chattisgarh"] <- "Chhattisgarh"
  x
}
num <- function(x) suppressWarnings(as.numeric(x))
is_year <- function(x) grepl("^(19|20)[0-9]{2}(\\.0)?(-[0-9]{2})?( *\\(.*\\))?$", trimws(x))
yr <- function(x) as.integer(substr(trimws(x), 1, 4))

# RBI Excel tables come in two shapes: years across the top, or states across the top.
read_rbi <- function(n) {
  f <- list.files(rbi, paste0("^", n, "T_.*XLSX$"), full.names = TRUE)
  f <- f[!grepl("\\(1\\)", f)]
  stopifnot(length(f) == 1)
  out <- list()
  for (s in excel_sheets(f)) {
    d <- as.matrix(suppressMessages(read_excel(f, s, col_names = FALSE, col_types = "text")))
    head <- NULL
    for (i in seq_len(nrow(d))) {
      r <- unname(d[i, !is.na(d[i, ])])
      if (length(r) < 2) next
      rest <- r[-1]
      if (sum(is_year(r)) >= 4 && all(is_year(r[-seq_len(length(r) - sum(is_year(r)))]))) {
        head <- yr(r[is_year(r)]); across <- "year"
      } else if (sum(clean(r) %in% known) >= 3) {
        head <- clean(rest); across <- "state"
      } else if (!is.null(head) && length(rest) == length(head)) {
        if (across == "year" && clean(r[1]) %in% known)
          out[[length(out) + 1]] <- data.frame(state = clean(r[1]), year = head, v = num(rest))
        if (across == "state" && is_year(r[1]))
          out[[length(out) + 1]] <- data.frame(state = head, year = yr(r[1]), v = num(rest))
      }
    }
  }
  d <- do.call(rbind, out)
  d <- d[d$state %in% known, ]
  stopifnot(!anyDuplicated(d[c("state", "year")]))
  d
}

# The 2015-16 handbook (PDF): older price-base series, population and density.
pdftotext <- Sys.which("pdftotext")
if (pdftotext == "") pdftotext <- "C:/Program Files/Git/mingw64/bin/pdftotext.exe"
hb <- list.files(rbi, "^HSIS.*pdf$", full.names = TRUE)
page <- function(p) system2(pdftotext, c("-raw", "-f", p, "-l", p, shQuote(hb), "-"), stdout = TRUE)
read_pdf <- function(pages, title) {
  out <- list()
  for (p in pages) {
    t <- page(p)
    stopifnot(any(grepl(title[1], t, fixed = TRUE)), any(grepl(title[2], t, fixed = TRUE)))
    h <- grep("^((19|20)[0-9]{2}(-[0-9]{2})? ?){4,}$", trimws(t), value = TRUE)[1]
    h <- yr(strsplit(trimws(h), " +")[[1]])
    for (line in t) {
      w <- strsplit(trimws(line), " +")[[1]]
      k <- length(w) - length(h)
      if (k < 1) next
      s <- clean(paste(w[seq_len(k)], collapse = " "))
      if (s %in% known)
        out[[length(out) + 1]] <- data.frame(state = s, year = h, v = num(gsub("\\*", "", w[-seq_len(k)])))
    }
  }
  d <- do.call(rbind, out)
  stopifnot(!anyDuplicated(d[c("state", "year")]))
  d
}

grid <- expand.grid(state = places, year = 2003:2020, stringsAsFactors = FALSE)
look <- function(d, s, y) d$v[match(paste(s, y), paste(d$state, d$year))]
# value for a place; Andhra Pradesh includes Telangana whenever Telangana has its own figure
total <- function(d, s, y) {
  v <- look(d, s, y)
  tg <- look(d, rep("Telangana", length(s)), y)
  ifelse(s == "Andhra Pradesh" & !is.na(tg), v + tg, v)
}
col <- function(d, shift = 0) total(d, grid$state, grid$year + shift)

cur_old <- read_pdf(50:51, c("TABLE 15", "Current Prices"))
con_old <- read_pdf(55:56, c("TABLE 16", "Constant Prices"))
con_99 <- read_pdf(54, c("TABLE 16", "1999-00"))
pc_old <- read_pdf(40:41, c("TABLE 13", "Current Prices"))
nsdp_old <- read_pdf(60:61, c("TABLE 17", "Current Prices"))
cur_new <- read_rbi(21)
con_new <- read_rbi(22)

grid$gsdp_old <- col(cur_old)
grid$real_old <- col(con_old)
# join the two price bases: scale the old series to the new one using the shared year 2011-12
link <- function(new, old) {
  total(new, grid$state, rep(2011, nrow(grid))) / total(old, grid$state, rep(2011, nrow(grid)))
}
grid$splice <- link(cur_new, cur_old)
grid$gsdp <- ifelse(grid$year < 2011, grid$gsdp_old * grid$splice, col(cur_new))      # Rs lakh
real <- ifelse(grid$year < 2011, grid$real_old * link(con_new, con_old), col(con_new))
grid$size <- log(real)
prev <- real[match(paste(grid$state, grid$year - 1), paste(grid$state, grid$year))]
grid$growth <- 100 * (real / prev - 1)
g04 <- 100 * (col(con_99) / col(con_99, -1) - 1)   # 2004-05 growth comes from the 1999-00 base
grid$growth[grid$year == 2004] <- g04[grid$year == 2004]

pct <- function(crore) 100 * crore * 100 / grid$gsdp   # 1 crore = 100 lakh
grid$capex_cr <- col(read_rbi(174))
grid$capex <- pct(grid$capex_cr)
grid$deficit <- pct(col(read_rbi(164)))
grid$credit <- pct(col(read_rbi(156), 1))               # end-March of the following calendar year

persons <- col(read_rbi(123))
grid$wage <- log(col(read_rbi(124)) * 1e5 / persons)    # Rs per person engaged
grid$prod <- log(col(read_rbi(127)) * 1e5 / persons)
grid$factory <- 100 * col(read_rbi(130)) / grid$gsdp

# power per person; Andhra Pradesh + Telangana weighted by population (2014-15 NSDP / per head)
pop <- function(s) look(nsdp_old, s, 2014) * 1e5 / look(pc_old, s, 2014)
people <- c(pop("Andhra Pradesh"), pop("Telangana"))
stopifnot(sum(people) > 80e6, sum(people) < 95e6)
w <- people[1] / sum(people)
power <- read_rbi(138)
ap <- look(power, grid$state, grid$year)
tg <- look(power, rep("Telangana", nrow(grid)), grid$year)
split <- grid$state == "Andhra Pradesh" & !is.na(tg)
grid$ap_weight <- ifelse(split, w, NA)
grid$power <- log(ifelse(split, w * ap + (1 - w) * tg, ap))

# land area (sq km) from the handbook's 2011 population (thousands) and density
census <- function(p, title) {
  t <- page(p)
  stopifnot(any(grepl(title, t, fixed = TRUE)))
  rows <- lapply(t, function(line) {
    w <- strsplit(trimws(line), " +")[[1]]
    k <- length(w) - 7                       # seven census years, last is 2011
    if (k < 1) return(NULL)
    data.frame(state = clean(paste(w[seq_len(k)], collapse = " ")), v = num(w[length(w)]))
  })
  d <- do.call(rbind, rows)
  d$v[match(grid$state, d$state)]
}
grid$area <- census(15, "TABLE 1:") * 1000 / census(21, "TABLE 7:")
grid$road <- log(100 * col(read_rbi(146), 1) / grid$area)   # km per 100 sq km

p <- merge(grid[grid$year %in% years, ], cm, by = c("state", "year"))
p$invest <- 100 * p$completed_rs_million * 10 / p$gsdp      # 1 million = 10 lakh
p$loginvest <- log1p(p$completed_rs_million)
p <- p[order(p$state, p$year), ]
write.csv(p, file.path(dir, "panel.csv"), row.names = FALSE)
cat("panel.csv written:", nrow(p), "rows\n")
