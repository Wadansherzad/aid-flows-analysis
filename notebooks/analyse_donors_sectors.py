"""Step 6b: run sql/05_donors_sectors.sql, validate, print key results.

1. Runs the SQL -> results/tables/t3_top_donors.csv and t4_sectors_2021.csv.
2. Checks: no missing sector codes / donor names; tagging keeps every row;
   sector groups add up to the Afghanistan totals from Step 6a; shares sum to 100%.
3. Prints top donors and the sector mix before/after 2021.
Run from the project root: python notebooks/analyse_donors_sectors.py
"""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
(ROOT / "results/tables").mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "data/processed/aid.duckdb"))
con.execute(f"SET file_search_path='{ROOT.as_posix()}'").fetchall()
con.execute("SET enable_progress_bar=false").fetchall()


def one(query: str):
    """Return the single result row of a query (fetchall closes the result; DuckDB 2.0 needs that)."""
    return con.execute(query).fetchall()[0]


# 1) Build result tables (only small aggregates come back: 20 + ~22 rows)
con.execute((ROOT / "sql/05_donors_sectors.sql").read_text()).fetchall()
t3 = con.execute("SELECT * FROM t3_top_donors").df()
t4 = con.execute("SELECT * FROM t4_sectors").df()

# 2) Validation
null_sector, null_donor = one("SELECT SUM((sector_code IS NULL)::INT), SUM((donor_name IS NULL)::INT) FROM crs_analysis")
n_base, n_tagged = one("SELECT (SELECT COUNT(*) FROM crs_analysis), (SELECT COUNT(*) FROM tagged_2010_24)")
afg_before, afg_after = one("SELECT before_2018_20, after_2022_24 FROM t2_periods WHERE recipient_group = 'Afghanistan'")
other_share = one("SELECT ROUND(100 * SUM(disbursement_usd_m) FILTER (WHERE sector_group = 'Other / unallocated') "
                  "/ SUM(disbursement_usd_m), 1) FROM tagged_2010_24 WHERE scope <> 'Non-fragile'")[0]
con.close()

print(f"missing sector_code: {null_sector:,} rows | missing donor_name: {null_donor:,} rows")
assert n_base == n_tagged, "tagging changed the row count"
afg = t4[t4.scope == "Afghanistan"]
assert abs(afg.avg_before_2018_20.sum() - afg_before) < 1 and abs(afg.avg_after_2022_24.sum() - afg_after) < 1, \
    "Afghanistan sectors do not add up to the 6a totals"
for scope, g in t4.groupby("scope"):
    assert abs(g.share_before_pct.sum() - 100) < 0.5 and abs(g.share_after_pct.sum() - 100) < 0.5, f"{scope} shares != 100%"
print(f"checks OK: {n_tagged:,} rows tagged, Afghanistan sectors match 6a, shares sum to 100%. "
      f"'Other / unallocated' = {other_share}% of fragile ODA")

# 3) Key results
cols = ["rank", "donor_name", "share_pct", "avg_before_2018_20", "avg_after_2022_24", "change_pct"]
for scope in ["Afghanistan", "All fragile"]:
    print(f"\nTop 10 donors - {scope} (share of 2010-24 total; avg USD m/yr before vs after):")
    print(t3[t3.scope == scope][cols].to_string(index=False))
cols = ["sector_group", "avg_before_2018_20", "avg_after_2022_24", "share_before_pct", "share_after_pct", "share_change_pp"]
for scope in ["Afghanistan", "Other fragile"]:
    print(f"\nSector mix - {scope}:")
    print(t4[t4.scope == scope][cols].to_string(index=False))
