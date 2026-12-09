"""Step 8: run sql/06_powerbi_export.sql, validate, print key results.

1. Runs the SQL -> dashboard/data/fact_aid.csv + 4 dimension CSVs (star schema, D11).
2. Checks: fact total = source total; no duplicate keys; every fact key exists in its
   dimension; ISO3 -> name/region is 1:1; Afghanistan sector shares match Step 6b (t4).
3. Prints row counts and file sizes.
Run from the project root: python notebooks/export_powerbi.py
"""
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard/data"
OUT.mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "data/processed/aid.duckdb"))
con.execute(f"SET file_search_path='{ROOT.as_posix()}'").fetchall()
con.execute("SET enable_progress_bar=false").fetchall()


def one(query: str):
    """Return the single result row of a query."""
    return con.execute(query).fetchall()[0]


# 1) Build and export (only aggregates leave DuckDB)
con.execute((ROOT / "sql/06_powerbi_export.sql").read_text()).fetchall()

# 2) Validation
checks = {}
src_rows, src_total = one("SELECT COUNT(*), SUM(disbursement_usd_m) FROM crs_analysis WHERE year <= 2024")
fact_rows, fact_total = one("SELECT COUNT(*), SUM(disbursement_usd_m) FROM fact_aid")
checks["fact total = source total (diff < $1m)"] = abs(src_total - fact_total) < 1
checks["fact: no duplicate keys"] = one(
    "SELECT COUNT(*) - COUNT(DISTINCT (year, donor_name, recipient_iso3, sector_group)) FROM fact_aid")[0] == 0
checks["fact: no missing values"] = one(
    "SELECT COUNT(*) FROM fact_aid WHERE year IS NULL OR donor_name IS NULL OR recipient_iso3 IS NULL "
    "OR sector_group IS NULL OR disbursement_usd_m IS NULL")[0] == 0
checks["ISO3 -> one name and region"] = one(
    "SELECT MAX(n) FROM (SELECT COUNT(DISTINCT (recipient_name, region_name)) n FROM crs_analysis GROUP BY recipient_iso3)")[0] == 1
for dim, key in [("dim_recipient", "recipient_iso3"), ("dim_donor", "donor_name"),
                 ("dim_sector", "sector_group"), ("dim_year", "year")]:
    checks[f"{dim}: keys unique"] = one(f"SELECT COUNT(*) - COUNT(DISTINCT {key}) FROM {dim}")[0] == 0
    checks[f"{dim}: covers all fact keys"] = one(
        f"SELECT COUNT(*) FROM (SELECT DISTINCT {key} FROM fact_aid) f ANTI JOIN {dim} d USING ({key})")[0] == 0

# Afghanistan sector shares (after 2022-24) must match Step 6b results
t4 = pd.read_csv(ROOT / "results/tables/t4_sectors_2021.csv")
t4_afg = t4[t4.scope == "Afghanistan"].set_index("sector_group")["share_after_pct"]
pbi_afg = con.execute("""
    SELECT sector_group, ROUND(100 * SUM(disbursement_usd_m) / SUM(SUM(disbursement_usd_m)) OVER (), 1) AS share
    FROM fact_aid WHERE recipient_iso3 = 'AFG' AND year BETWEEN 2022 AND 2024 GROUP BY sector_group
""").df().set_index("sector_group")["share"]
checks["AFG sector shares = Step 6b"] = (t4_afg.sub(pbi_afg, fill_value=0).abs() <= 0.1).all()

# 3) Results
print(f"Source rows 2010-24: {src_rows:,} -> fact rows: {fact_rows:,}  (total ${fact_total/1000:,.0f}bn)")
for f in sorted(OUT.glob("*.csv")):
    print(f"  {f.name:<20} {f.stat().st_size/1e6:6.2f} MB")
for name, ok in checks.items():
    print(("PASS " if ok else "FAIL ") + name)
print(con.execute("SELECT scope, COUNT(*) n FROM dim_recipient GROUP BY scope ORDER BY n").fetchall())
