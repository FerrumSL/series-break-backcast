# backcast 1.0.0 (not released)

No result in `results/` changes; `results/reference_rki_jump25.csv` and `_jump50.csv` are new.

- `find_break()` takes an optional `reference` series and tests log(x / reference), so a change
  shared with the reference does not count as a break. On German disease counts by state it
  raised the share of inserted +50% jumps found from 35% to 73%, 3% to 39% and 11% to 18% for
  three diseases (`scripts/reference_rki.R`, README).

- `splice_indicator(spec = "growth")` stops with fewer than 4 periods shared with `new`. With 3
  it fitted a line through two yearly changes and reported R2 = 1 with no residual error.
- `splice_difference()` warns when the shift takes an early value to zero or below.
- `splice_mixed()` documentation corrected: a `rho` near 0 does not approach interpolation. It
  shares interpolation's starting point (no error in `base`) but puts most of the correction
  just before the link. Documented what happens before `base`, and the half-life form of `rho`
  (de la Fuente 2013, equation 24).

## Fixes
* A numeric `link` (such as `2002`) works in every splice; before, `splice_ratio()` returned NA and
  `splice_interpolate()` failed with "subscript out of bounds".
* All entry points check their input: numeric, named by year, no duplicates, no NA or infinite
  values, all positive. Errors name the function and the first bad period. Unsorted input is sorted.
* `backcast_growth()` stops when `from` equals `to` or a period is not in the table.
* `backcast_compare()` keeps a `note` column; an indicator that does not reach back far enough gives
  NA for those years and the spread uses the methods that do have a value.
* `find_break()` no longer flags smooth slowing growth as a break. It fits a quadratic trend and
  takes its p-value from an AR(1) bootstrap (before: sup-F on a linear trend with asymptotic
  critical values, which reported a break in 97.5% of curved, autocorrelated no-break series; now 8.5-11%).
  It now returns a list with `reason`. See `results/simulation_find_break.csv`.
* `splice_indicator()` with an indicator that does not vary over the fit window failed with
  "missing value where TRUE/FALSE needed" in the levels specification. It now stops and says
  the indicator does not vary.
* `backcast_growth()` takes `from` and `to` as strings, as the other functions take years.
* `backcast_validate()` counts the growth error over the hidden span in years. It divided by the
  number of periods, so a series with every other year gave about twice the growth error. Repeated `hide` years no longer give
  duplicate rows, and hiding every new year stops with its own message.

## New
* `splice_indicator()` returns its fit (`attr(, "fit")`), warns when it extrapolates over more periods
  than it was fitted on, and has `spec = "growth"`.
* `backcast_validate()` reports the growth error over a multi-year hidden span.
* `scripts/simulation.R` (size and power of `find_break()`) and `scripts/simulation_splice.R`
  (bias and RMSE of each splice under five distortions).
* Validation by hide length and leave-one-case-out tables in `results/`.

## Documentation
* README: input rules, terms, data licences, claims reworded as "estimated" or "if ... is right".
* README rewritten in the order of the breakpointdrift README, with the detail moved to
  `docs/method.md`. The validation says what archived WDI releases can test: the GDP case is a
  control, the 2025 industry case a tie, the population case a revision of UN estimates, and
  the difference and indicator splices do not get a fair test there. The population backcast
  presents each method as one assumption.
* DESCRIPTION gives the author as in breakpointdrift.
