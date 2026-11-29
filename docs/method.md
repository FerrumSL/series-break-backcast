# How backcast works

This page holds the detail behind the [README](../README.md): the terms, the splices, the break
test, what the automated tests check, the validation on Kazakhstan revisions and the two
Kazakhstan backcasts.

## Terms

- Old series: the figures measured the old way, up to some year.
- New series: the figures measured the new way, from some year on.
- Link: the year or years published both ways that tie the two together.
- Base: the year in which the old series is assumed correct, such as its base year or a census
  year.
- Backcast: the new series extended back over the years only the old series covers. It is an
  estimate, never a published figure.
- Splice: any method that makes a backcast.

## The splices

Every splice takes `old` and `new`, named numeric vectors whose names are years, and returns the
new series extended back to the first old year.

`splice_ratio()` multiplies the old series by new/old at the link. It keeps the old growth rates
and moves the whole level gap to the start of the series. `splice_difference()` adds new - old
at the link. It keeps the old absolute changes, and warns when the shift takes an early value
to zero or below. With several link years the ratio splice uses sum(new) / sum(old) over them
and the difference splice mean(new - old).

`splice_interpolate()` follows Prados de la Escosura (2016). The old series is assumed correct
in `base`, and the gap with the new series to have built up gradually from then to the link, as
the old weights went out of date. The ratio new/old grows geometrically from 1 in `base` to its
value at the link, and stays 1 before `base`. It needs both series in the same units: after a
change of reference year the two are in prices of different years, the ratio is never 1, and
the premise does not hold.

`splice_mixed()` follows de la Fuente (2013). The old series is assumed wrong already in `base`
by a share `rho` of the gap at the link, and the error to grow geometrically from there, as it
would if it came from activities the old series missed that grow faster than the rest. In logs
the error is d_T rho^((T - t) / T), with t counted from `base` and T the link. `rho = 1` is the
ratio splice. As `rho` falls towards 0 the error in `base` goes to zero, as interpolation
assumes, but the path differs. Interpolation spreads the gap evenly in logs, while a small `rho`
puts most of the correction just before the link: halfway between `base` and the link,
interpolation applies half of the gap and `rho = 0.01` a tenth. Before `base` the same formula
continues, so the correction keeps shrinking. de la Fuente leaves `rho` to judgement, or sets
it from a half-life H of the error, the number of years back from the link over which it
halves: rho = 0.5^(T / H).

`splice_indicator()` fits the new series on a related indicator over the years both cover, then
predicts the new series back from the indicator. It ignores the old series, so it does not
inherit its errors, and needs an indicator measured the same way throughout. `spec = "levels"`
regresses log(new) on log(indicator) and needs 3 shared years. On two trending series this can
be a spurious regression, extrapolated outside the fit window, so the function warns when the
backcast covers more years than the fit or the elasticity is outside 0 to 3.
`spec = "growth"` regresses yearly log changes, needs at least 4 consecutive shared years, and
rebuilds the level backwards from the first new year. Both return the fit (elasticity, R2,
residual SE, n, fit window) as `attr(, "fit")`. The result is the median path (exp of the
fitted log), not the mean; `lognormal_correction_pct` in the fit says how far apart the two are.

`backcast_compare()` runs every method that applies and adds `spread_pct`, the range across
methods in each year as a percentage of their mean, and `note`, which names the methods with no
value in a year (an indicator that does not reach back that far). `backcast_growth()` gives each
method's average yearly growth between two years. `backcast_validate()` hides the first years
of the new series, backcasts them from the rest, and returns the signed error in each year and,
with two or more hidden years, the error in average yearly growth over the hidden span.

## The break test

`find_break()` fits log(x) on a quadratic time trend, so that smooth slowing or speeding growth
is not read as a break, and takes the sup-F statistic for one break in that model (Andrews
1993). Its p-value comes from a parametric bootstrap under the no-break model, with AR(1)
errors fitted to the residuals, because asymptotic critical values reject far too often on
short autocorrelated annual series. If the test rejects at `level`, the break is dated by least
squares (Bai and Perron 2003, via `strucchange`). Each segment has at least `h` years (4 by
default). The function returns the first year of the new segment, the p-value and a reason
(`ok`, `no_break`, `too_short`, `failed`).

`scripts/simulation.R` measures its false-break rate and power on 22-year series, 200 runs per
setting, with 199 bootstrap draws in each run (`results/simulation_find_break.csv`):

| Noise | Curvature | No break | 5% jump | 10% jump |
|---|---|--:|--:|--:|
| independent | none | 5.0% | 53.0% | 99.0% |
| AR(1), 0.7 | none | 11.0% | 57.5% | 99.5% |
| independent | slowing growth | 5.5% | 65.0% | 99.5% |
| AR(1), 0.7 | slowing growth | 8.5% | 60.5% | 100% |

The nominal level is 5% and the Monte Carlo SE about 2 points. The jump is always in 2011, the
middle of the series; detected jumps were dated at the true year (median error 0). The earlier
version of the test (sup-F on a linear trend with asymptotic critical values) reported a break
in 97.5% of curved, autocorrelated series with no break.

## What the automated tests check

`tests/testthat/test_backcast.R` has two kinds of test. Some have hand-worked answers, written
out as literals. The others build a true series growing 3% a year, distort it in a known way to
make the old one, and check which methods recover it. Those show that the code inverts its own
model, not that a method is accurate on real data; accuracy is the subject of the validation
below.

- A constant level factor: the ratio splice is exact, the difference splice is not.
- A constant amount: the difference splice is exact, the ratio splice is not.
- A gap that builds up from 2005 to 20% at the 2015 link: interpolation is exact, and the ratio
  splice gives 1.8% a year of growth for 2000-2015 against the true 3%.
- An exact or slightly noisy indicator: the indicator splice recovers the level; the growth
  specification chains back to hand-worked values.
- An error that grows geometrically from a share of the gap: mixed splicing is exact, and with
  `rho = 1` it equals the ratio splice.
- With no distortion all methods agree and the spread is zero.
- Validation on a published overlap gives zero error for the method whose assumption holds, and
  counts growth over years when the series has gaps.
- `find_break()` dates a 10% level jump, finds nothing in a steady noisy series, does not flag
  a smooth slowing autocorrelated series, and leaves the caller's random state alone.
- Bad input (missing, zero, negative or duplicate values, unsorted years, names that are not
  years, an indicator that does not vary) stops with the function and period named, or is
  handled as documented.
- Integer series the size of a population do not overflow.

## Validation on Kazakhstan revisions

The World Bank keeps every past release of its World Development Indicators (WDI Database
Archives, API source 57). Where a later release revised a series' history, the earlier release
is the old series and the later one the new series, published for the same years. Kazakhstan's
national accounts in WDI come from the Bureau of National Statistics as chained volumes rescaled
to a reference year (2005 today, per WDI's country notes). The reference year in each release
can be read off the data, as the year where constant and current prices match. It was 1995 in
the October 2009 release, 2000 from December 2010 and 2005 from December 2014. WDI's population
figures come from the UN World Population Prospects.

`scripts/kazakhstan.R` takes four revisions, hides the first years of the new series, backcasts
them from the old one, and compares with what was published. A new release carries its own
method back only to its reference year (before it, the new series is the old one rescaled by a
constant), so only years from that reference year on are hidden. Mean absolute error of the
backcast, % of the published level (`results/kazakhstan.csv`; cases in
`results/kazakhstan_cases.csv`):

| Case | Change | Hidden | Ratio | Difference | Interpolation | Indicator (electricity / oil) |
|---|---|---|--:|--:|--:|--:|
| Industry value added, Dec 2014 release | reference year 2000 to 2005, growth rates revised | 2005-2008 | 1.29 | 5.41 | n/a | 4.12 / 19.66 |
| Industry value added, Dec 2025 release | history revised, mostly from 2009 on | 2005-2014 | 0.45 | 0.46 | 0.41 | |
| GDP, Dec 2014 release (control) | reference year 2000 to 2005, growth rates unchanged | 2005-2008 | 0.00 | 5.01 | n/a | 1.63 / 33.04 |
| Population, Dec 2024 release | UN estimates revised back to 1995 | 2009-2015 | 0.11 | 0.28 | 1.69 | |

The indicators are electricity production (kWh, IEA energy balances via WDI) and oil production
(TWh, Energy Institute Statistical Review via Our World in Data), fitted on the new-method years
after the hidden ones: 2009-2011 for electricity and 2009-2013 for oil. The causes in the
"Change" column are read from the data; they have not been checked against the Bureau's or the
World Bank's release notes.

What the cases can and cannot show:

- The archived releases mostly show how the World Bank rescales a series between releases. When
  a release only moves the reference year, its back years are the old ones times a constant,
  which is the ratio splice by construction. The GDP case is that control.
- The 2025 industry revision is a tie: differences under 0.1 percentage points count as a tie,
  and the three methods are within 0.05 of each other.
- The population case is a revision of UN estimates, not a change of method at a statistical
  office.
- The December 2014 industry release, where growth rates were revised, is the one informative
  national-accounts case. The ratio splice gives 5.9% a year of growth over 2005-2009 against
  6.2% published.
- The difference splice and the indicators do not get a fair test. On the two reference-year
  changes the releases are in prices of different years, so the gap is a factor and a constant
  shift cannot fit (it gives industry 3.3% a year against 6.2%, GDP 3.1% against 6.0%). The
  indicators are fitted on three and five years. Over 2009-2013 oil output barely moved while
  industry grew, so the oil elasticity is 2.2 and its backcast overshoots.
- Interpolation does not apply to a change of reference year (see above). Where both releases
  are in the same units, it was lowest on the 2025 industry revision (a tie) and highest on
  population.

Leave one case out (`results/validation_leave_one_out.csv`): choosing between the ratio and
difference splices, the two that apply in every case, by their mean error on the other three
cases picks the ratio splice every time. Its errors on the held-out cases are 1.29%, 0.45%,
0.00% and 0.11%. With four cases, one of them a control, this cannot rank methods in general,
and no multiplicity adjustment is applied or claimed.

Hide length (`results/validation_by_hide_length.csv`): the error of every method when only the
first 1, 2, ... years are hidden. Errors grow with the number of years hidden; with one year
hidden all methods are exact on the 2025 industry revision.

## Splice simulation

`scripts/simulation_splice.R` makes a true series, distorts it in five ways to make the old one,
adds 1% noise, and backcasts with each splice (500 runs per cell, `results/simulation_splice.csv`).
Root mean squared error of the backcast level, in percent, for 3% true growth and a 3-year link:

| Truth | Ratio | Difference | Interpolation | Mixed (rho 0.5) |
|---|--:|--:|--:|--:|
| constant ratio | 0.9 | 7.6 | 13.4 | 7.6 |
| constant difference | 5.1 | 1.2 | 16.7 | 11.4 |
| gap grows linearly in logs from base | 13.3 | 25.9 | 0.5 | 6.0 |
| gap grows quadratically in logs | 15.8 | 29.2 | 2.5 | 8.3 |
| level shift plus drift | 6.8 | 16.7 | 6.7 | 1.2 |

Each distortion is one method's assumption, and interpolation and mixed splicing are given the
true base year, so each method wins on its own row by construction. The table shows how large
the error is when a method's assumption is wrong; it cannot say which assumption holds in real
data. The file also has bias, growth error, other link lengths, no noise and 1% true growth.

## Kazakhstan industry value added back to 1995

The December 2014 release measures industry on the 2005 reference year. Taking it as published
from 2005 and backcasting 1995-2004 from the December 2013 release gives
(`results/industry_backcast.csv`, `results/industry_growth.csv`):

![Industry value added, backcast with four methods](../results/industry_backcast.png)

| Method | Average growth 1995-2013 |
|---|---|
| ratio | 6.5% a year |
| difference | 4.4% a year |
| indicator: oil production | 9.4% a year |
| indicator: electricity production | 2.2% a year |
| as published by the World Bank | 6.5% a year |

The World Bank's published back years agree with the ratio splice to within rounding, which is
a reproduction check, not evidence that the ratio splice is right. The other three rows come
from methods that do not suit this case (see the validation above). The two releases are in
prices of different years, which rules out a constant shift, and the indicators fail in
opposite directions: power output fell by 29% from 1995 to 1999 while industry held level, and
oil output rose fourfold from 1995 to 2013, faster than the rest of industry.

## Kazakhstan population across the 2021 census

The Bureau of National Statistics estimates the population at the start of each year from the
last census plus births and arrivals, minus deaths and departures. Its published series
([stat.gov.kz dynamic tables](https://stat.gov.kz/ru/industries/social-statistics/demography/dynamic-tables/))
is based on the 2009 census up to the start of 2021 and on the 2021 census from the start of
2022. The census correction was not spread back. The accounting identity holds to the person in
every year except 2021-2022, where the population rises by 380,751 (2.0%) more than births,
deaths and migration explain. That residual is the evidence for the break. `find_break()` puts
the break at 2022 with bootstrap p = 0.002, the smallest it can give with 499 draws; this only
supports the identity.

`scripts/bns_population.R` rebuilds the old-method population at the start of 2022 with the
Bureau's own method (2021 plus 2021's births, minus its deaths, plus its net migration). This
gives the one year measured both ways, so the only overlap year is constructed, not published.
It then backcasts 2009-2021 (`results/population_backcast.csv`, `results/population_growth.csv`):

| Method | 2009 | 2021 | Average growth 2009-2021 |
|---|---|---|---|
| as published (old method) | 15.98 m | 18.88 m | 1.40% a year |
| ratio | 16.30 m | 19.25 m | 1.40% a year |
| difference | 16.36 m | 19.26 m | 1.37% a year |
| interpolation (2009 census assumed correct) | 15.98 m | 19.23 m | 1.55% a year |
| mixed, `rho = 0.5` | 16.14 m | 19.24 m | 1.47% a year |

Each row is one assumption about where the 380,751 people came from. Interpolation assumes the
2009 count was correct and spreads the correction evenly over the twelve years; if so, growth
was about 0.15 points a year faster than published. The ratio splice assumes the whole gap was
already there in 2009, which puts 2% more people in Kazakhstan that year than the 2009 census
counted. Mixed splicing with `rho = 0.5` assumes half of it was. Which is closer depends on the
quality of the two censuses, which this package does not assess; interpolation also had the
largest error on the WDI population revision above. For comparison, the UN estimates in the
December 2024 WDI release (`SP.POP.TOTL` in `data/raw/wdi_kaz_vintages.csv`) give 1.45% a year
for mid-2009 to mid-2021 and also raise 2009, which is the mixed splice's assumption.

## Background

Bill Martin argues that the ONS's 2014 splice of post-war UK investment was a mistake that is
still in the official historic accounts
([Cambridge CBR Working Paper 543, 2025](https://www.jbs.cam.ac.uk/wp-content/uploads/2025/07/cbr-wp543.pdf)).
Prados de la Escosura's argument for interpolation is also in an open working paper
([CAGE WP 202, 2014](https://warwick.ac.uk/fac/soc/economics/research/centres/cage/manage/publications/202-2014_leandro_prados_de_la_escosura.pdf)).

## Data

- World Bank WDI Database Archives (CC BY 4.0): industry value added, GDP and population, and
  electricity production, downloaded October 2026 into `data/raw/wdi_kaz_vintages.csv`.
- Oil production: Energy Institute Statistical Review of World Energy via Our World in Data,
  downloaded October 2026 into `data/raw/owid_oil_production_kaz.csv`. Check their current
  terms before reuse.
- Population, births, deaths and net migration: Bureau of National Statistics of Kazakhstan
  dynamic tables, downloaded October 2026 into `data/raw/bns_population.csv` (official
  statistics, source cited).

The scripts download only what is missing from `data/raw/`. The CI reruns the two Kazakhstan
scripts from the stored files and checks that the CSV files in `results/` do not change.

## References

Andrews, D. W. K. (1993). Tests for parameter instability and structural change with unknown
change point. *Econometrica* 61(4), 821-856.

Bai, J. and Perron, P. (2003). Computation and analysis of multiple structural change models.
*Journal of Applied Econometrics* 18(1), 1-22.

de la Fuente, A. (2013). A mixed splicing procedure for economic time series. BBVA Research
Working Paper 13/02.

Prados de la Escosura, L. (2016). Mismeasuring long-run growth: the bias from splicing national
accounts, the case of Spain. *Cliometrica* 10(3), 251-275.
