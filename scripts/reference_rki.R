# Does find_break() with a reference series find a break in one region that the series alone
# misses? Data: German notifiable diseases by federal state (RKI SurvStat), yearly 2001-2025.
# Each state's series is tested alone and against the rest of the country, first unaltered,
# then with a +25% jump inserted from a random year in the middle half. A hit is a break dated
# within one year of the jump.
#
# Data (not in the repository: SurvStat reuse terms not checked), about 2 minutes per disease:
#   python3 scripts/survstat.py fetch Campylobacter-Enteritis data/rki/Campy.csv 2001 2025
#   python3 scripts/survstat.py fetch Salmonellose data/rki/Salmo.csv 2001 2025
#   python3 scripts/survstat.py fetch Norovirus-Gastroenteritis data/rki/Noro.csv 2001 2025
# Run from the package root: Rscript scripts/reference_rki.R [1.5]   (about 6 minutes per jump size)

source("R/backcast.R")
set.seed(1)
reps <- 10; B <- 199
jump <- as.numeric(c(commandArgs(TRUE), "1.25")[1])   # Rscript scripts/reference_rki.R 1.5 for +50%
rows <- list()
for (dis in c("Campy", "Salmo", "Noro")) {
  d <- read.csv(file.path("data/rki", paste0(dis, ".csv")), encoding = "UTF-8")
  d <- d[d$state != "Unknown", ]
  d$count[is.na(d$count)] <- 0                      # an empty SurvStat cell is no case notified
  a <- tapply(d$count, list(d$year, d$state), sum)
  for (s in colnames(a)) {
    x <- a[, s]; ref <- rowSums(a) - x
    if (min(x) < 1) next
    yrs <- as.numeric(rownames(a)); mid <- yrs[7:(length(yrs) - 6)]
    for (method in c("alone", "reference")) {
      fb <- function(v) find_break(v, B = B, reference = if (method == "reference") ref)
      flag <- !is.na(fb(x)$period)
      hits <- vapply(seq_len(reps), function(i) {
        k <- sample(mid, 1); v <- x * ifelse(yrs >= k, jump, 1)
        p <- fb(v)$period; !is.na(p) && abs(p - k) <= 1
      }, logical(1))
      rows[[length(rows) + 1]] <- data.frame(disease = dis, state = s, method = method,
                                             flags_unaltered = flag, power = mean(hits))
    }
  }
}
r <- do.call(rbind, rows)
dir.create("results", showWarnings = FALSE)
write.csv(r, sprintf("results/reference_rki_jump%d.csv", round(100 * (jump - 1))), row.names = FALSE)
print(aggregate(cbind(flags_unaltered, power) ~ disease + method, r, mean), digits = 2)
