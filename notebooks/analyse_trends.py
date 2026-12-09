"""Step 6a: run sql/04_trends.sql, validate the results, print key numbers.

1. Runs the SQL -> results/tables/t1_yearly_trend.csv and t2_before_after_2021.csv.
2. Checks: 15 years, fragile + non-fragile = total (no row lost or double-counted),
   T1 grand total equals the cleaned data total, Afghanistan present every year.
3. Prints the before/after table and a few headline numbers.
Run from the project root: python notebooks/analyse_trends.py
"""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
(ROOT / "results/tables").mkdir(parents=True, exist_ok=True)
con = duckdb.connect(str(ROOT / "data/processed/aid.duckdb"))
con.execute(f"SET file_search_path='{ROOT.as_posix()}'").fetchall()
con.execute("SET enable_progress_bar=false").fetchall()

# 1) Build the result tables (only aggregates come back to Python: 15 + 3 rows)
con.execute((ROOT / "sql/04_trends.sql").read_text()).fetchall()
t1 = con.execute("SELECT * FROM t1_yearly").df()
t2 = con.execute("SELECT * FROM t2_periods").df()
base_total = con.execute("SELECT SUM(disbursement_usd_m) FROM crs_analysis").fetchall()[0][0]
con.close()

# 2) Validation
assert len(t1) == 15 and t1.year.min() == 2010 and t1.year.max() == 2024, "expected 2010-2024"
gap = (t1.fragile_usd_m + t1.non_fragile_usd_m - t1.total_usd_m).abs().max()
assert gap < 0.01, f"fragile + non-fragile != total (max gap {gap})"
assert abs(t1.total_usd_m.sum() - base_total) < 0.01, "T1 total differs from crs_analysis"
assert t1.afghanistan_usd_m.notna().all(), "Afghanistan missing in some year"
print(f"checks OK: 15 years, groups add up, total ${t1.total_usd_m.sum()/1000:,.0f}bn matches crs_analysis")

# 3) Key results
r = t1.set_index("year")
print(f"fragile share of country ODA: 2010 {r.fragile_share_pct[2010]}% | 2020 {r.fragile_share_pct[2020]}% "
      f"| 2024 {r.fragile_share_pct[2024]}%")
print(f"Afghanistan $m: 2010 {r.afghanistan_usd_m[2010]:,.0f} | 2020 {r.afghanistan_usd_m[2020]:,.0f} "
      f"| 2021 {r.afghanistan_usd_m[2021]:,.0f} | 2022 {r.afghanistan_usd_m[2022]:,.0f} "
      f"| 2024 {r.afghanistan_usd_m[2024]:,.0f}")
print("\nAverage yearly disbursements, USD m (constant prices):")
print(t2.to_string(index=False))
