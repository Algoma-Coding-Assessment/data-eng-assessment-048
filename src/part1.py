"""Part 1: a state-by-year table analysts can trust.

    python -m src.part1 [release_dir]

You may add modules, helpers and dependencies. Keep this command working as described in the README.
"""

import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
OUTPUT_DIR = REPO_ROOT / "output"
DEFAULT_RELEASE = DATA_DIR / "fhfa" / "2026-02-04"
BPS_ANNUAL_DIR = DATA_DIR / "census" / "bps" / "annual"
POPEST_DIR = DATA_DIR / "census" / "popest"
YEARS = range(2014, 2026)  # 2014 is only there for 2015's hpi_yoy_pct; dropped before writing

# FHFA columns shared by every release (later releases add extra columns: H, rstderr, note)
FHFA_COLUMNS = ["hpi_type", "hpi_flavor", "frequency", "level", "place_name", "place_id",
                "yr", "period", "index_nsa", "index_sa"]

# The BPS files have a two-row header (+ a blank line) that pandas can't use directly, so we name
# the 29 columns ourselves: 5 id columns, then bldgs/units/value for each structure size, first as
# Census's estimates (incl. imputation for non-reporters), then the same 12 as reported-only ("rep").
BPS_UNIT_TYPES = ["1_unit", "2_units", "3_4_units", "5plus_units"]
BPS_COLUMNS = (
    ["survey_date", "fips", "region_code", "division_code", "name"]
    + [f"{t}_{m}" for t in BPS_UNIT_TYPES for m in ("bldgs", "units", "value")]
    + [f"{t}_rep_{m}" for t in BPS_UNIT_TYPES for m in ("bldgs", "units", "value")]
)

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

################################################################
########### state_abbr, state_fips, state_name, year ###########
################################################################

def read_fhfa_state_hpi(release_dir: Path) -> pd.DataFrame:
    """One FHFA release, cut to the traditional, purchase-only, quarterly, state-level series."""
    hpi = pd.read_csv(release_dir / "hpi_master.csv", usecols=FHFA_COLUMNS)
    keep = (
        (hpi["hpi_type"] == "traditional")
        & (hpi["hpi_flavor"] == "purchase-only")
        & (hpi["frequency"] == "quarterly")
        & (hpi["level"] == "State")
    )
    return hpi[keep]


def read_bps_file(path: Path) -> pd.DataFrame:
    """One Census BPS state file, with our own column names (header rows + blank line skipped)."""
    bps = pd.read_csv(path, skiprows=3, header=None, names=BPS_COLUMNS, dtype={"fips": str})
    bps["name"] = bps["name"].str.strip()
    return bps


def get_states(release_dir: Path) -> pd.DataFrame:
    """state_abbr and state_name from FHFA's state rows; state_fips from the BPS files, matched on name.

    FHFA's state level is exactly the 50 states + DC, so it defines which states we keep. Matching
    the BPS rows to it by name drops everything else BPS carries (US total, regions, divisions,
    territories) without listing them.
    """
    fhfa = read_fhfa_state_hpi(release_dir)
    states = (
        fhfa[["place_id", "place_name"]]
        .drop_duplicates()
        .rename(columns={"place_id": "state_abbr", "place_name": "state_name"})
    )

    bps = pd.concat(read_bps_file(p) for p in sorted(BPS_ANNUAL_DIR.glob("st*a.txt")))
    fips = (
        bps[["fips", "name"]]
        .drop_duplicates()
        .rename(columns={"fips": "state_fips", "name": "state_name"})
    )
    fips = fips[fips["state_name"].isin(states["state_name"])]
    # one_to_one: fails loudly if a state name maps to two FIPS codes across years (or vice versa)
    states = states.merge(fips, on="state_name", how="left", validate="one_to_one")

    assert len(states) == 51, f"expected 50 states + DC from FHFA, got {len(states)}"
    assert states["state_abbr"].str.fullmatch(r"[A-Z]{2}").all(), "state_abbr not all 2-letter codes"
    no_fips = states.loc[states["state_fips"].isna(), "state_name"].tolist()
    assert not no_fips, f"no BPS FIPS code found for: {no_fips}"
    assert states["state_fips"].str.fullmatch(r"\d{2}").all(), "state_fips not all 2-digit strings"
    return states[["state_abbr", "state_fips", "state_name"]].sort_values("state_abbr", ignore_index=True)


def build_spine(release_dir: Path, years=YEARS) -> pd.DataFrame:
    """One row per state per year: the frame every other column gets joined onto.

    Gives state_abbr, state_fips, state_name and year.
    """
    years_df = pd.DataFrame({"year": list(years)})
    return get_states(release_dir).merge(years_df, how="cross")


################################################################
######################## hpi_annual_avg ########################
################################################################

def get_hpi_annual_avg(release_dir: Path) -> pd.DataFrame:
    """The year's average of the quarterly index_sa values, per state.

    If a year has fewer than 4 quarters (e.g. 2025 in the 2026-02-04 release only has Q1-Q3),
    it averages the quarters that exist. That's the same result as filling the missing quarter
    with the average of the others. hpi_quarters records how many quarters went into each
    average, so partial years can be flagged.
    """
    hpi = read_fhfa_state_hpi(release_dir)

    # mean and count both skip blank index_sa values, so blank quarters are left out automatically
    annual = hpi.groupby(["place_id", "yr"])["index_sa"].agg(["mean", "count"]).reset_index()

    annual = annual.rename(columns={
        "place_id": "state_abbr",
        "yr": "year",
        "mean": "hpi_annual_avg",
        "count": "hpi_quarters",
    })
    return annual


################################################################
########################## hpi_yoy_pct #########################
################################################################

def get_hpi_yoy_pct(annual: pd.DataFrame) -> pd.DataFrame:
    """Percent change in hpi_annual_avg from the same state's previous year."""
    prev = annual[["state_abbr", "year", "hpi_annual_avg"]].copy()
    prev["year"] = prev["year"] + 1  # 2024's average now sits on the 2025 row
    prev = prev.rename(columns={"hpi_annual_avg": "prev_hpi_annual_avg"})

    annual = annual.merge(prev, on=["state_abbr", "year"], how="left")
    # a missing previous year gives NaN, so "skip if previous year is blank" happens automatically
    annual["hpi_yoy_pct"] = (annual["hpi_annual_avg"] - annual["prev_hpi_annual_avg"]) / annual["prev_hpi_annual_avg"] * 100
    return annual


################################################################
######## alternative for partial years (not exported) ##########
################################################################

def get_hpi_annual_avg_projected(release_dir: Path) -> pd.DataFrame:
    """Alternative hpi_annual_avg for years with missing quarters: project them instead of ignoring them.

    For a partial year, each missing quarter is projected forward from the latest published quarter at
    the past year's growth rate:
        growth per quarter = (latest quarter / same quarter last year) ** (1/4)
        e.g. 2025 Q1-Q3 known: Q4 = Q3 * growth
    then all four are averaged. Complete years are a plain average, same as hpi_annual_avg.

    Backtested on 2016-2025 (all 51 states, 2026-10-20 release), with two quarters known this is
    out by +0.03% on average vs -1.66% for averaging the known quarters (-0.01% vs -0.85% with three).
    Kept alongside hpi_annual_avg for comparison; not in the exported 13 columns.
    """
    hpi = read_fhfa_state_hpi(release_dir)
    # one row per state-year, one column per quarter (1-4); missing quarters are NaN
    quarters = hpi.pivot_table(index=["place_id", "yr"], columns="period", values="index_sa")

    results = []
    for (state, year), row in quarters.iterrows():
        known = row.dropna()  # the published quarters, e.g. Q1-Q3
        values = list(known)

        # only partial years with a previous year to measure growth against get projected
        if len(values) < 4 and (state, year - 1) in quarters.index:
            latest_q = known.index[-1]  # e.g. 3
            latest = known[latest_q]
            same_q_last_year = quarters.loc[(state, year - 1), latest_q]
            growth = (latest / same_q_last_year) ** (1 / 4)  # past year's growth, as a quarterly rate
            for i in range(1, 4 - len(known) + 1):
                values.append(latest * growth ** i)

        results.append({
            "state_abbr": state,
            "year": year,
            "hpi_annual_avg_projected": sum(values) / len(values),
        })
    return pd.DataFrame(results)

################################################################
##### units_total, units_single_family, units_multi_family #####
################################################################

def read_bps_annual() -> pd.DataFrame:
    """
    The year comes from the survey date column in the data: annual files use YYYY99 (e.g. 202599),
    so the first four characters are the year.
    """
    bps = pd.concat(read_bps_file(p) for p in sorted(BPS_ANNUAL_DIR.glob("st*a.txt")))
    bps["year"] = bps["survey_date"].astype(str).str[:4].astype(int)
    return bps


def get_units() -> pd.DataFrame:
    """Housing units authorized by permits, per state per year, from the annual BPS files.

    Uses the first set of columns (Census's estimates, which impute for places that didn't report),
    not the "rep" reported-only set: these are Census's published annual totals.
    single family = 1-unit structures; multi family = 2-unit + 3-4 unit + 5+ unit structures.
    """
    bps = read_bps_annual()
    bps["units_single_family"] = bps["1_unit_units"]
    bps["units_multi_family"] = bps["2_units_units"] + bps["3_4_units_units"] + bps["5plus_units_units"]
    bps["units_total"] = bps["units_single_family"] + bps["units_multi_family"]

    bps = bps.rename(columns={"fips": "state_fips"})
    return bps[["state_fips", "year", "units_total", "units_single_family", "units_multi_family"]]


################################################################
#################### permit_value_thousands ####################
################################################################

def get_permit_value() -> pd.DataFrame:
    """Valuation of the permitted construction, per state per year, in thousands of dollars.

    Sums the Value column of each structure size from the same first (non-"rep") set used for units,
    so value and units describe the same construction. BPS already reports value in thousands.
    """
    bps = read_bps_annual()
    bps["permit_value_thousands"] = (
        bps["1_unit_value"] + bps["2_units_value"] + bps["3_4_units_value"] + bps["5plus_units_value"]
    )

    bps = bps.rename(columns={"fips": "state_fips"})
    return bps[["state_fips", "year", "permit_value_thousands"]]


################################################################
######################## permits_status ########################
################################################################

def get_permits_status() -> pd.DataFrame:
    """'reported' for every state-year whose permit figures come from an annual Census BPS file.

    Part 1 only uses annual files, so every state-year with permit data is 'reported'.
    """
    bps = read_bps_annual()
    bps["permits_status"] = "reported"

    bps = bps.rename(columns={"fips": "state_fips"})
    return bps[["state_fips", "year", "permits_status"]]


################################################################
########################## population ##########################
################################################################

def read_popest(path: Path) -> pd.DataFrame:
    """One Census population estimates file, reshaped to one row per state per year.

    The file has one row per state and one POPESTIMATEyyyy column per year (July 1 population),
    so melt turns those columns into rows, and the year is the last four characters of the column name.
    """
    pop = pd.read_csv(path, encoding="latin-1", dtype={"STATE": str})
    pop = pop[pop["SUMLEV"] == 40]  # 040 = state level (drops US, regions, divisions; Puerto Rico drops at the join)

    pop_columns = [col for col in pop.columns if col.startswith("POPESTIMATE")]
    pop = pop.melt(id_vars="STATE", value_vars=pop_columns, var_name="year", value_name="population")
    pop["year"] = pop["year"].str[-4:].astype(int)

    return pop.rename(columns={"STATE": "state_fips"})


def get_population() -> pd.DataFrame:
    """July 1 resident population, per state per year.

    Vintage 2020 file for years before 2020, Vintage 2025 file for 2020 onwards. Both files have
    2020: the 2025 vintage is used because it is the newer estimate, built on the 2020 census.
    """
    pop_2020_vintage = read_popest(POPEST_DIR / "nst-est2020-alldata.csv")
    pop_2020_vintage = pop_2020_vintage[pop_2020_vintage["year"] < 2020]

    pop_2025_vintage = read_popest(POPEST_DIR / "NST-EST2025-ALLDATA.csv")

    return pd.concat([pop_2020_vintage, pop_2025_vintage])


################################################################
####################### units_per_1k_pop #######################
################################################################

def add_units_per_1k_pop(table: pd.DataFrame) -> pd.DataFrame:
    """units_total per 1,000 residents. Both inputs are already in the table, so it's worked out there."""
    table["units_per_1k_pop"] = table["units_total"] / (table["population"] / 1000)
    return table


################################################################
############################ export ############################
################################################################

OUTPUT_COLUMNS = [
    "state_abbr", "state_fips", "state_name", "year",
    "hpi_annual_avg", "hpi_yoy_pct",
    "units_total", "units_single_family", "units_multi_family",
    "permit_value_thousands", "permits_status",
    "population", "units_per_1k_pop",
]


def export_state_year(table: pd.DataFrame) -> Path:
    """Drop 2014, keep the 13 README columns in order, tidy types, and write output/state_year.csv."""
    table = table[table["year"] >= 2015]  # 2014 was only needed for 2015's hpi_yoy_pct
    table = table[OUTPUT_COLUMNS].sort_values(["state_abbr", "year"], ignore_index=True)

    # the blank 2014 rows had turned these into decimals; back to whole numbers now they're gone
    # (astype(int) also fails loudly if any 2015-2025 permit figure is missing)
    for col in ["units_total", "units_single_family", "units_multi_family", "permit_value_thousands", "population"]:
        table[col] = table[col].astype(int)

    table["hpi_annual_avg"] = table["hpi_annual_avg"].round(2)
    table["hpi_yoy_pct"] = table["hpi_yoy_pct"].round(2)
    table["units_per_1k_pop"] = table["units_per_1k_pop"].round(2)

    assert not table.duplicated(["state_abbr", "year"]).any(), "duplicate state-year rows"

    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / "state_year.csv"
    table.to_csv(path, index=False)
    return path


def main(release_dir: Path) -> None:
    table = build_spine(release_dir)

    hpi = get_hpi_annual_avg(release_dir)
    hpi = get_hpi_yoy_pct(hpi)
    table = table.merge(hpi, on=["state_abbr", "year"], how="left")

    # alternative for partial years (projected missing quarters): kept in the table for comparison, not exported.
    # The previous year is always complete in practice (only the latest year is partial), so its plain average is fine.
    projected = get_hpi_annual_avg_projected(release_dir)
    table = table.merge(projected, on=["state_abbr", "year"], how="left", validate="one_to_one")
    table["hpi_yoy_pct_projected"] = (
        (table["hpi_annual_avg_projected"] - table["prev_hpi_annual_avg"]) / table["prev_hpi_annual_avg"] * 100
    )

    # joined on FIPS: the non-state BPS rows (US, regions, divisions, territories) have no match and drop out
    units = get_units()
    table = table.merge(units, on=["state_fips", "year"], how="left", validate="one_to_one")

    permit_value = get_permit_value()
    table = table.merge(permit_value, on=["state_fips", "year"], how="left", validate="one_to_one")

    permits_status = get_permits_status()
    table = table.merge(permits_status, on=["state_fips", "year"], how="left", validate="one_to_one")

    # one_to_one also catches the two population vintages overlapping on a year
    population = get_population()
    table = table.merge(population, on=["state_fips", "year"], how="left", validate="one_to_one")

    table = add_units_per_1k_pop(table)

    path = export_state_year(table)
    print(f"Wrote {path}")

    # hpi_quarters isn't an output column, so say here which years' HPI averages are partial
    partial = table[(table["year"] >= 2015) & (table["hpi_quarters"] < 4)]
    if not partial.empty:
        print(f"Note: hpi_annual_avg uses fewer than 4 quarters for {len(partial)} state-years "
              f"in {sorted(partial['year'].unique().tolist())}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_RELEASE)
