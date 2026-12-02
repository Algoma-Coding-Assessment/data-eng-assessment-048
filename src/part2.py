"""Part 2: the current year.

    python -m src.part2 [release_dir]

You may add modules, helpers and dependencies. Keep this command working as described in the README.
"""

import sys
from pathlib import Path

import pandas as pd

from src.part1 import (
    DATA_DIR,
    DEFAULT_RELEASE,
    add_units_per_1k_pop,
    build_table,
    export_state_year,
    get_permit_value,
    get_units,
    print_partial_hpi_years,
    read_bps_file,
)

BPS_YTD_DIR = DATA_DIR / "census" / "bps" / "ytd"
ESTIMATE_YEAR = 2026
YEARS = range(2014, ESTIMATE_YEAR + 1)  # Part 1's years plus 2026

PERMIT_COLUMNS = ["units_total", "units_single_family", "units_multi_family", "permit_value_thousands", "permits_status"]


################################################################
############################ read ##############################
################################################################

def read_bps_ytd() -> pd.DataFrame:
    """Every year-to-date (January-August) BPS file stacked into one table, with a year column.

    Same layout as the annual files. survey_date is YYYY08 (e.g. 202608), so the first four
    characters are the year.
    """
    bps = pd.concat(read_bps_file(p) for p in sorted(BPS_YTD_DIR.glob("st*y.txt")))
    bps["year"] = bps["survey_date"].astype(str).str[:4].astype(int)
    return bps


################################################################
###################### scaling per state #######################
################################################################

def get_ytd_share() -> pd.DataFrame:
    """
    For every year with both files (2015-2025): share = Jan-Aug units / full-year units. Each state
    gets its own median share across those years. The median ignores one-off years such as 2020
    (COVID) and 2022, where one state's Jan-Aug figure was revised above its full-year figure, without 
    having to choose which years to drop due to outliers.
    """
    ytd = get_units(read_bps_ytd())
    annual = get_units()

    # inner join: only years that have both a Jan-Aug and a full-year figure (2026 has no full year yet)
    both = ytd.merge(annual, on=["state_fips", "year"], suffixes=("_ytd", "_annual"))
    both["ytd_share"] = both["units_total_ytd"] / both["units_total_annual"]

    return both.groupby("state_fips")["ytd_share"].median().reset_index()


################################################################
######################## 2026 permits ##########################
################################################################

def estimate_permits() -> pd.DataFrame:
    """Full-year 2026 permits per state: the Jan-Aug 2026 figures divided by the state's ytd_share.

    Single-family, multi-family and value are each scaled, then the total is single + multi so
    the unit mix still adds up after rounding.
    """
    ytd = read_bps_ytd()
    ytd = ytd[ytd["year"] == ESTIMATE_YEAR]

    estimate = get_units(ytd).merge(get_permit_value(ytd), on=["state_fips", "year"])
    estimate = estimate.merge(get_ytd_share(), on="state_fips")

    for col in ["units_single_family", "units_multi_family", "permit_value_thousands"]:
        estimate[col] = (estimate[col] / estimate["ytd_share"]).round().astype(int)
    estimate["units_total"] = estimate["units_single_family"] + estimate["units_multi_family"]
    estimate["permits_status"] = "estimated"

    return estimate[["state_fips", "year", "ytd_share"] + PERMIT_COLUMNS]


################################################################
####################### 2026 population ########################
################################################################

def estimate_population(table: pd.DataFrame) -> pd.DataFrame:
    """2026 population per state: 2025 population grown at the state's 2024->2025 rate.

    Neither Census file has 2026. This continues the past year's growth, the same idea as the
    HPI projection.
    """
    pop = table.pivot(index="state_fips", columns="year", values="population")
    estimate = (pop[ESTIMATE_YEAR - 1] * pop[ESTIMATE_YEAR - 1] / pop[ESTIMATE_YEAR - 2]).round()

    is_2026 = table["year"] == ESTIMATE_YEAR
    table.loc[is_2026, "population"] = table.loc[is_2026, "state_fips"].map(estimate)
    return table

def build_table_with_2026(release_dir: Path) -> pd.DataFrame:
    """Part 1's table with 2026 added: 2026 HPI comes from the release (missing quarters projected),
    and the other columns are estimated from past years' data.
    """
    table = build_table(release_dir, YEARS)

    # swap the blank 2026 permit columns for the estimates
    is_2026 = table["year"] == ESTIMATE_YEAR
    rows_2026 = table[is_2026].drop(columns=PERMIT_COLUMNS)
    rows_2026 = rows_2026.merge(estimate_permits(), on=["state_fips", "year"], how="left", validate="one_to_one")
    table = pd.concat([table[~is_2026], rows_2026], ignore_index=True)

    table = estimate_population(table)
    table = add_units_per_1k_pop(table)  # recalculated now 2026 has units and population

    return table

def main(release_dir: Path) -> None:
    table = build_table_with_2026(release_dir)
    path = export_state_year(table)
    print(f"Wrote {path} (with {ESTIMATE_YEAR} rows)")
    print_partial_hpi_years(table)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_RELEASE)
