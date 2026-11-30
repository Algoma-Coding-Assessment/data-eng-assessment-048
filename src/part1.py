"""Part 1: a state-by-year table analysts can trust.

    python -m src.part1 [release_dir]

You may add modules, helpers and dependencies. Keep this command working as described in the README.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUTPUT_DIR = REPO_ROOT / "output"
DEFAULT_RELEASE = DATA_DIR / "fhfa" / "2026-02-04"

#explored data models in data_exploration.ipynb
#following columns come from the following data sets with the original name afterward
#state_abbr, state_fips, state_name - fhfa tables place_id, bps tables FIPS, fhfa place_name
#create year column, one year row from 2014-2025 for each state + DC no data from tables needed
#hpi_annual_avg, hpi_type == traditional, hpi_flavor == purchase-only, frequency == quarterly, level == State., avg of quarterly values in index_sa blank!=0, skip if blank, if not all four quarters exist, average the three and make that the missing quarter (flag in notes of this column and yoy pct that this occured)
#hpi_yoy_pct, (current year hpi_annual_avg - previous year hpi_annual_avg)/previous year hpi_annual_avg * 100, skip if previous year is blank
#units_total, units_single_family, units_multi_family, census bps annual tables, single family is 1-unit units, multi-family is 2+ unit units, total is single + multi
#permit_value_thousands, census bps annual tables, sum of all normal permit value columns (non rep), already in thousands
#permits_status, part 1 will be reported as all data comes from existing files
#population, popest 2020 file for pre 2020 data (take 2020 from 2025 file as data may have been updated in new drop and may be more accurate), popest 2025 file for 2020-2025 data, matching year to column
#units_per_1k_pop, divide units_total by population/1000

#NOTE: drop all non-us states and dc from the census bps tables (us virgin islands, puerto rico, etc.), will hard code once, drop if not in
#NOTE: drop 2014 after yoy for 205 has been calculated

def main(release_dir: Path) -> None:
    raise NotImplementedError


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_RELEASE)
