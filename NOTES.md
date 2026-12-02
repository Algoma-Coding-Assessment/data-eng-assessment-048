# Notes

## Part 1: judgement calls

**Two population figures for 2020.** The Vintage 2020 file (2010–2020) and the Vintage 2025 file (2020–2025) both have 2020, and they disagree by up to ~6% (DC −5.9%, New Jersey +4.4%). I used Vintage 2025 for 2020–2025 because it is the newer estimate, built on the 2020 census, and Vintage 2020 for 2015–2019 because it's the only source for those years. The cost is that the step between 2019 and 2020 in `population` and `units_per_1k_pop` may come from switching vintages, not from real change.

**Years with missing quarters.** The default release (2026-02-04) only has Q1–Q3 of 2025. I project each missing quarter forward from the latest published quarter at the past year's growth rate, then average all four. I first averaged only the published quarters, but that understates a rising year. Using claude, i did a backtest on 2016–2025, it was out by −0.85% with three quarters known, against −0.01% for the projection. `python -m src.part1` prints which years include projected quarters.

**Which permit columns.** Each BPS file reports every figure twice: Census's estimate, which fills in places that didn't report, and a reported-only ("rep") version. I used the estimate. It's Census's published annual total and matches the public check (Alabama 2025 = 19,061). Additionally, the estimate matches how most national data are created (like population), as statistically reliable estimates.

**Rounding.** The README doesn't specify any. I rounded `hpi_annual_avg`, `hpi_yoy_pct` and `units_per_1k_pop` to 2 decimal places, FHFA's own precision, and only at export, so `hpi_yoy_pct` is calculated from unrounded averages.

## What the table can't tell an analyst
- Possibly, the 2019→2020 step in population (see above).
- HPI levels aren't comparable across states. Every state is 100 in 1991 Q1, so compare growth, not levels.
- Permits are authorizations, not completions, and permit value is construction cost, not market value.

## Part 2: judgement calls

**Scaling January–August permits to a full year.** Each state gets its own scaling: its median share of a year's permits issued by August, across 2015–2025. I considered dropping outlier years like 2020 (COVID), but the median handles them simply. I thought about weighting more recent years higher for ytd %, but did not want to complicate things, and 10 years is a relatively compact timeline. This may apply if there were more years of data we were working with.

**2026 population.** Neither Census file has 2026, so I grew each state's 2025 population at its 2024→2025 rate.

**2026 HPI.** The default release has no 2026 quarters, so 2026 HPI is blank there. The later releases have one or two quarters, and the rest are projected as in Part 1.

## Part 3: judgement calls

**Every release is kept.** Each row in `hpi_quarterly` and `state_year` is tagged with its `release_date` (the folder name), so revised values sit side by side instead of overwriting each other. `hpi_as_of(d)` and `state_year_as_of(d)` pick the newest release on or before `d` and return only its rows. A date before the first release returns nothing.

**Re-running changes nothing.** Loading a release deletes that release's rows and inserts them again in one transaction, so a second run gives the same rows.

**`hpi_revisions` shows every quarter**, not just revised ones, plus a `revision` column (new − old). Quarters that are new in the latest release appear with `old_index_sa` blank.

**`state_year` includes the 2026 rows** from Part 2, since that's the latest version of the table.

## Part 4: answer
TODO

## Running this on a schedule
TODO

## How I used AI
TODO
