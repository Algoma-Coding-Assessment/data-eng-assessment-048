-- hpi_revisions: each quarter's index_sa in the two most recent releases, side by side.
DROP VIEW IF EXISTS hpi_revisions;

CREATE VIEW hpi_revisions AS
WITH new_release AS (
    SELECT * FROM hpi_quarterly
    WHERE release_date = (SELECT max(release_date) FROM hpi_quarterly)
),
old_release AS (
    SELECT * FROM hpi_quarterly
    WHERE release_date = (
        SELECT DISTINCT release_date FROM hpi_quarterly
        ORDER BY release_date DESC
        OFFSET 1 LIMIT 1
    )
)
SELECT
    state_abbr,
    year,
    quarter,
    o.index_sa AS old_index_sa,
    n.index_sa AS new_index_sa,
    n.index_sa - o.index_sa AS revision
FROM old_release o
FULL OUTER JOIN new_release n USING (state_abbr, year, quarter)
ORDER BY state_abbr, year, quarter;