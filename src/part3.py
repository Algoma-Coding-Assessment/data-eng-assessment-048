"""Part 3: history.

    python -m src.part3 [release_dir]
"""

import os
import sys
from pathlib import Path
import pandas as pd

from datetime import date
from src.part1 import read_fhfa_state_hpi, format_state_year
from src.part2 import build_table_with_2026

import psycopg2
from psycopg2.extras import execute_values

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://takehome:takehome@localhost:5432/takehome")
REVISIONS_SQL = REPO_ROOT / "sql" / "revisions.sql"

CREATE_HPI_QUARTERLY = """
CREATE TABLE IF NOT EXISTS hpi_quarterly (
    release_date date    NOT NULL,
    state_abbr   text    NOT NULL,
    year         integer NOT NULL,
    quarter      integer NOT NULL,
    index_sa     numeric NOT NULL,
    PRIMARY KEY (release_date, state_abbr, year, quarter)
);
"""

CREATE_STATE_YEAR = """
CREATE TABLE IF NOT EXISTS state_year (
    release_date           date    NOT NULL,
    state_abbr             text    NOT NULL,
    state_fips             text    NOT NULL,
    state_name             text    NOT NULL,
    year                   integer NOT NULL,
    hpi_annual_avg         numeric,
    hpi_yoy_pct            numeric,
    units_total            integer,
    units_single_family    integer,
    units_multi_family     integer,
    permit_value_thousands bigint,
    permits_status         text,
    population             integer,
    units_per_1k_pop       numeric,
    PRIMARY KEY (release_date, state_abbr, year)
);
"""

HPI_COLUMNS = {"state_abbr": "text", "year": "integer", "quarter": "integer", "index_sa": "numeric"}

STATE_YEAR_COLUMNS = {
    "state_abbr": "text", "state_fips": "text", "state_name": "text", "year": "integer",
    "hpi_annual_avg": "numeric", "hpi_yoy_pct": "numeric",
    "units_total": "integer", "units_single_family": "integer", "units_multi_family": "integer",
    "permit_value_thousands": "bigint", "permits_status": "text",
    "population": "integer", "units_per_1k_pop": "numeric",
}

def get_hpi_quarterly(release_dir: Path) -> pd.DataFrame:
    hpi = read_fhfa_state_hpi(release_dir)
    hpi = hpi.rename(columns = {"place_id": "state_abbr", "yr": "year", "period": "quarter"})
    hpi["release_date"] = date.fromisoformat(release_dir.name)
    return hpi[["release_date", "state_abbr", "year", "quarter", "index_sa"]]

def load_release(conn, table: str, create_sql: str, df: pd.DataFrame) -> None:
    """Create the table if needed, then replace this release's rows with df's rows.

    df must have a release_date column. Re-running for the same release gives the same rows.
    """
    release_date = df["release_date"].iloc[0]
    columns = ", ".join(df.columns)

    # pandas blanks (NaN) would be stored as the number NaN, not NULL, so convert them to None first
    df = df.astype(object).where(df.notna(), None)
    rows = list(df.itertuples(index=False, name=None))

    with conn.cursor() as cur:
        cur.execute(create_sql)
        # table and column names come from this code, not from outside input, so an f-string is safe here;
        # the values still go through %s
        cur.execute(f"DELETE FROM {table} WHERE release_date = %s", (release_date,))
        execute_values(cur, f"INSERT INTO {table} ({columns}) VALUES %s", rows)

def as_of_function_sql(function: str, table: str, columns: dict, order_by: str) -> str:
    """SQL for a function returning `columns` from the newest release of `table` on or before date d."""
    returns = ", ".join(f"{col} {col_type}" for col, col_type in columns.items())  # "state_abbr text, year integer, ..."
    select = ", ".join(f"t.{col}" for col in columns)                                # "t.state_abbr, t.year, ..."
    return f"""
CREATE OR REPLACE FUNCTION {function}(d date)
RETURNS TABLE ({returns})
LANGUAGE sql STABLE
AS $$
    SELECT {select}
    FROM {table} t
    WHERE t.release_date = (
        SELECT max(release_date) FROM {table} WHERE release_date <= d
    )
    ORDER BY {order_by};
$$;
"""

def main(release_dir: Path) -> None:
    release_date = date.fromisoformat(release_dir.name)

    hpi = get_hpi_quarterly(release_dir)

    state_year = format_state_year(build_table_with_2026(release_dir))
    state_year.insert(0, "release_date", release_date)  # first column, to match the table

    conn = psycopg2.connect(DATABASE_URL)
    with conn:  # both tables in one transaction: either both load or neither does
        load_release(conn, "hpi_quarterly", CREATE_HPI_QUARTERLY, hpi)
        load_release(conn, "state_year", CREATE_STATE_YEAR, state_year)
        with conn.cursor() as cur:
            cur.execute(as_of_function_sql("hpi_as_of", "hpi_quarterly", HPI_COLUMNS, "t.state_abbr, t.year, t.quarter"))
            cur.execute(as_of_function_sql("state_year_as_of", "state_year", STATE_YEAR_COLUMNS, "t.state_abbr, t.year"))
            cur.execute(REVISIONS_SQL.read_text())
    conn.close()
    print(f"Loaded release {release_date}: {len(hpi)} HPI rows, {len(state_year)} state-year rows")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DATA_DIR / "fhfa" / "2026-02-04")
