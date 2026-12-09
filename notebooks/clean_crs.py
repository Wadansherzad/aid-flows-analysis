"""Step 5a: run sql/02_clean.sql and validate the result.

1. Counts rows (and disbursement total) after each cleaning rule R1-R5, so every drop is visible.
2. Runs sql/02_clean.sql -> data/processed/crs_clean.parquet + view crs_clean.
3. Checks the output: row count matches R5, no duplicates left, missing values in key columns.
Run from the project root: python notebooks/clean_crs.py
"""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data/processed/aid.duckdb"))
con.execute(f"SET file_search_path='{ROOT.as_posix()}'").fetchall()
con.execute("SET enable_progress_bar=false").fetchall()


def one(query: str):
    """Return the single result row of a query (fetchall closes the result; DuckDB 2.0 needs that)."""
    return con.execute(query).fetchall()[0]


# 1) Row counts after each rule (same filters as 02_clean.sql)
steps = {
    "R0 raw":                 "SELECT * FROM crs_raw",
    "R1 years 2010-2024":     "SELECT * FROM crs_raw WHERE year BETWEEN 2010 AND 2024",
}
steps["R2 ODA only"] = steps["R1 years 2010-2024"] + " AND category = 10"
steps["R3 countries only"] = steps["R2 ODA only"] + " AND regexp_matches(de_recipientcode, '^[A-Z]{3}$')"
steps["R4 drop duplicates"] = f"SELECT DISTINCT * FROM ({steps['R3 countries only']})"
steps["R5 drop no-money rows"] = (f"SELECT * FROM ({steps['R4 drop duplicates']}) "
                                  "WHERE usd_commitment_defl IS NOT NULL OR usd_disbursement_defl IS NOT NULL")
prev = None
for name, sql in steps.items():
    n, disb = one(f"SELECT COUNT(*), SUM(usd_disbursement_defl)/1000 FROM ({sql})")
    drop = "" if prev is None else f"  dropped={prev - n:,}"
    print(f"{name:<24} rows={n:>9,}  disb=${disb:,.0f}bn{drop}")
    prev = n
expected = n

# 2) Build the cleaned Parquet file
con.execute((ROOT / "sql/02_clean.sql").read_text()).fetchall()

# 3) Validate the output
rows, dups, null_disb, null_donor, null_sector, size_check = one("""
    SELECT COUNT(*),
           COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM crs_clean)),
           ROUND(100 * AVG((disbursement_usd_m IS NULL)::INT), 2),
           SUM((donor_name IS NULL)::INT),
           SUM((sector_name IS NULL)::INT),
           COUNT(DISTINCT recipient_iso3)
    FROM crs_clean""")
mb = (ROOT / "data/processed/crs_clean.parquet").stat().st_size / 1e6
print(f"output rows={rows:,} (expected {expected:,})  same-looking rows in kept columns={dups:,}  "
      f"disb missing={null_disb}%  null donor={null_donor}  null sector={null_sector}  "
      f"countries={size_check}  file={mb:.0f} MB")
con.close()
