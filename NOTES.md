# Notes

## Part 1: judgement calls

**Two population figures for 2020.** The Vintage 2020 file (2010–2020) and the Vintage 2025 file (2020–2025) both have 2020, and they disagree by up to ~6% (DC −5.9%, New Jersey +4.4%). I used Vintage 2025 for 2020–2025 because it is the newer estimate, built on the 2020 census, and Vintage 2020 for 2015–2019 because it's the only source for those years. The cost is that the step between 2019 and 2020 in `population` and `units_per_1k_pop` may come from switching vintages, not from real change.

**Years with missing quarters.** The default release (2026-02-04) only has Q1–Q3 of 2025. I averaged the quarters that exist, and took that value for the missing quarter. `python -m src.part1` prints which years are partial. With the default release, 2025's `hpi_yoy_pct` compares a three-quarter average with a full 2024. The later releases have all four quarters so the part 1 code would not report any years with less than 4 quarters.

**Which permit columns.** Each BPS file reports every figure twice: Census's estimate, which fills in places that didn't report, and a reported-only ("rep") version. I used the estimate. It's Census's published annual total and matches the public check (Alabama 2025 = 19,061). Additionally, the estimate matches how most national data are created (like population), as statistically reliable estimates.

**Rounding.** The README doesn't specify any. I rounded `hpi_annual_avg`, `hpi_yoy_pct` and `units_per_1k_pop` to 2 decimal places, FHFA's own precision, and only at export, so `hpi_yoy_pct` is calculated from unrounded averages.

## What the table can't tell an analyst
- Possibly, the 2019→2020 step in population (see above).
- HPI levels aren't comparable across states. Every state is 100 in 1991 Q1, so compare growth, not levels.
- Permits are authorizations, not completions, and permit value is construction cost, not market value.

## Part 2
TODO

## Part 3
TODO

## Part 4: answer
TODO

## Running this on a schedule
TODO

## How I used AI
TODO
