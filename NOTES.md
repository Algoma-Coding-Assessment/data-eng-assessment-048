# Notes

## Part 1: judgement calls

**Two population figures for 2020.** The Vintage 2020 file (2010–2020) and the Vintage 2025 file (2020–2025) both have 2020, and they disagree by up to ~6% (DC −5.9%, New Jersey +4.4%). I used Vintage 2025 for 2020–2025 because it is the newer estimate, built on the 2020 census, and Vintage 2020 for 2015–2019 because it's the only source for those years. The cost is that the step between 2019 and 2020 in `population` and `units_per_1k_pop` may come from switching vintages, not from real change.

**Years with missing quarters.** The default release (2026-02-04) only has Q1–Q3 of 2025. I averaged the quarters that exist, and took that value for the missing quarter. `python -m src.part1` prints which years are partial. With the default release, 2025's `hpi_yoy_pct` compares a three-quarter average with a full 2024. The later releases have all four quarters so the part 1 code would not report any years with less than 4 quarters.

Averaging only the published quarters understates a rising year. Q1–Q3 sit earlier in the year than the full-year average. Backtesting 2016–2025 (all 51 states, 2026-10-20 release, hiding the later quarters) found it is out by −0.85% on average with three quarters known and −1.66% with two. An alternative is in the code but not exported: `get_hpi_annual_avg_projected` in `src/part1.py` projects each missing quarter forward from the latest published quarter at the past year's growth rate ((latest quarter ÷ same quarter last year)^(1/4) per quarter), then averages all four. In the same backtest it is out by −0.01% (three quarters) and +0.03% (two quarters). It sits in the table before export as `hpi_annual_avg_projected` and `hpi_yoy_pct_projected`. Switching means exporting those in place of `hpi_annual_avg` and `hpi_yoy_pct`. I kept the plain average for now because the README defines `hpi_annual_avg` as the year's average of published data, and a projection is an estimate.

**Which permit columns.** Each BPS file reports every figure twice: Census's estimate, which fills in places that didn't report, and a reported-only ("rep") version. I used the estimate. It's Census's published annual total and matches the public check (Alabama 2025 = 19,061). Additionally, the estimate matches how most national data are created (like population), as statistically reliable estimates.

**Rounding.** The README doesn't specify any. I rounded `hpi_annual_avg`, `hpi_yoy_pct` and `units_per_1k_pop` to 2 decimal places, FHFA's own precision, and only at export, so `hpi_yoy_pct` is calculated from unrounded averages.

## What the table can't tell an analyst
- Possibly, the 2019→2020 step in population (see above).
- HPI levels aren't comparable across states. Every state is 100 in 1991 Q1, so compare growth, not levels.
- Permits are authorizations, not completions, and permit value is construction cost, not market value.

## Part 2: judgement calls

**Scaling Jan–Aug 2026 permits to a full year.** Each state gets its own scaling factor: the median, over 2015–2025, of (Jan–Aug units ÷ full-year units) from the year-to-date and annual files. 2026 = Jan–Aug 2026 ÷ that share. I considered dropping 2020 (COVID delayed spring permits) and outlier years, such as one state in 2022 whose Jan–Aug figure is larger than its full year after revisions. The median ignores those without choosing years by hand. Single family, multi family and value are scaled by the same state share, and total = single + multi after rounding, so the unit mix still adds up. Backtest (estimate each year 2016–2025 from the other years' shares): the typical error is about 5% of the full-year total. Using only last year's share is worse (about 6%). A single national share does about as well as per-state shares on average, so per-state is mainly a guard for states whose permit timing differs from the national pattern.

**2026 HPI.** At most two 2026 quarters are published (Q1 in 2026-07-14, Q1–Q2 in 2026-10-20), so 2026 uses the projected average from Part 1 (`get_hpi_annual_avg_projected`). The default release (2026-02-04) has no 2026 quarters, so 2026 HPI is left blank rather than forecast with no 2026 data. Earlier years keep Part 1's plain average, including 2025 in the default release, so Part 2 only adds rows and doesn't change Part 1's.

**2026 population.** There's no 2026 estimate (the latest file is Vintage 2025), so it's projected from 2025 at each state's 2024→2025 growth rate. This feeds `units_per_1k_pop` for 2026, so that is an estimate too, though `permits_status` only marks the permit figures.

## Part 3
TODO

## Part 4: answer
TODO

## Running this on a schedule
TODO

## How I used AI
TODO
