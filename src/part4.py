"""Part 4: the answer.

    python -m src.part4
"""

import os
from pathlib import Path

import pandas as pd
import psycopg2

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "output"
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://takehome:takehome@localhost:5432/takehome")

# study period, fixed for every release
START_YEAR = 2015
END_YEAR = 2025


def read_state_year(as_of: str) -> pd.DataFrame:
    """The state-year table as built from the newest release on or before as_of (Part 3's state_year_as_of)."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM state_year_as_of(%s)", (as_of,))
            columns = [col.name for col in cur.description]
            rows = cur.fetchall()
    finally:
        conn.close()

    table = pd.DataFrame(rows, columns=columns)
    # Postgres numeric columns arrive as Python Decimals; convert to normal floats for the maths
    for col in ["hpi_annual_avg", "hpi_yoy_pct", "units_per_1k_pop"]:
        table[col] = table[col].astype(float)
    return table


#function to find percent change in price between 2015 housing prices and 2025 housing prices for each state
#fix study period to 2015-2025 for all calculations, otherwise there will be major differences, and avoids most estimated hpis
def get_price_growth(state_year: pd.DataFrame) -> pd.DataFrame:
    """Percent change in hpi_annual_avg from START_YEAR to END_YEAR, per state.
    """
    # one row per state, one column per year
    hpi = state_year.pivot(index="state_abbr", columns="year", values="hpi_annual_avg")

    growth = (hpi[END_YEAR] / hpi[START_YEAR] - 1) * 100
    return growth.rename("price_growth_pct").reset_index()

#function to find permits per 1000 people over study period (assuming permits get built)
def get_units_per_1k(state_year: pd.DataFrame) -> pd.DataFrame:
    """Housing units permitted per 1,000 residents over START_YEAR-END_YEAR, per state.

    Total units_total across the period divided by the state's average population over the same
    years, times 1,000. Scaling by population stops big states ranking high just for being big.
    """
    period = state_year[state_year["year"].between(START_YEAR, END_YEAR)]

    per_state = period.groupby("state_abbr").agg(
        total_units=("units_total", "sum"),
        avg_population=("population", "mean"),
    ).reset_index()

    per_state["units_per_1k"] = per_state["total_units"] / (per_state["avg_population"] / 1000)
    return per_state[["state_abbr", "units_per_1k"]]

#function to find ratio of housing difference to permits since 2015 for each state
def get_rankings(state_year: pd.DataFrame) -> pd.DataFrame:
    """Rank states by price growth relative to housing built over START_YEAR-END_YEAR, highest first.

    ratio = price_growth_pct / units_per_1k: percentage points of price growth per unit permitted
    per 1,000 residents. High = prices rose a lot for how little was built.
    """
    rankings = get_price_growth(state_year).merge(get_units_per_1k(state_year), on="state_abbr", validate="one_to_one")
    rankings["growth_per_unit_built"] = rankings["price_growth_pct"] / rankings["units_per_1k"]

    rankings = rankings.sort_values("growth_per_unit_built", ascending=False, ignore_index=True)
    rankings.insert(0, "rank", range(1, len(rankings) + 1))
    return rankings

#run scenario calculations for each release to see if answer changes
def get_release_dates() -> list:
    """Every release loaded into the database by Part 3, oldest first."""
    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT DISTINCT release_date FROM state_year ORDER BY release_date")
            dates = [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
    return dates


def main() -> None:
    release_dates = get_release_dates()
    assert release_dates, "no releases in the database: run python -m src.part3 for each release first"

    rankings = {d: get_rankings(read_state_year(d)) for d in release_dates}
    latest = release_dates[-1]

    # the answer: rankings from the newest release
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / "rankings.csv"
    rankings[latest].round(2).to_csv(path, index=False)
    print(f"Wrote {path} (release {latest})")

    # does the answer depend on the release? compare each older release's ranks with the newest
    for d in release_dates[:-1]:
        compare = rankings[d][["state_abbr", "rank"]].merge(
            rankings[latest][["state_abbr", "rank"]], on="state_abbr", suffixes=("_old", "_latest")
        )
        moves = (compare["rank_old"] - compare["rank_latest"]).abs()
        same_top10 = list(rankings[d]["state_abbr"].head(10)) == list(rankings[latest]["state_abbr"].head(10))
        print(f"{d} vs {latest}: top 10 {'unchanged' if same_top10 else 'changed'}, "
              f"{(moves > 0).sum()} states moved, by at most {moves.max()} places")


if __name__ == "__main__":
    main()
