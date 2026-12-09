"""Step 4: load the raw CRS data into DuckDB and profile it.

What it does:
1. Opens (or creates) data/processed/aid.duckdb and runs sql/01_load_raw.sql (creates view crs_raw).
2. Profiles every column with DuckDB's SUMMARIZE (type, distinct count, % missing) -> one row per column.
3. Checks exact duplicate rows (whole-file and 2010+).
4. Saves the column profile to data/processed/profile_columns.csv (small: ~102 rows).
Only aggregates come back into Python; the raw table is never loaded into pandas.
"""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect(str(ROOT / "data/processed/aid.duckdb"))
con.execute(f"SET file_search_path='{ROOT.as_posix()}'").fetchall()
con.execute((ROOT / "sql/01_load_raw.sql").read_text()).fetchall()


def scalar(query: str):
    """Run a query that returns one value. fetchall() fully reads (closes) the result,
    which DuckDB 2.0 requires before the next query on the same connection."""
    return con.execute(query).fetchall()[0][0]


# 1) Basic shape
rows = scalar("SELECT COUNT(*) FROM crs_raw")
rows_2010 = scalar("SELECT COUNT(*) FROM crs_raw WHERE Year >= 2010")
ncols = len(con.execute("DESCRIBE crs_raw").fetchall())
print(f"rows={rows:,}  rows_2010+={rows_2010:,}  columns={ncols}")

# 2) Column profile (SUMMARIZE scans the file once and returns 1 row per column)
prof = con.execute("SELECT column_name, column_type, approx_unique, null_percentage "
                   "FROM (SUMMARIZE crs_raw)").df()
prof.to_csv(ROOT / "data/processed/profile_columns.csv", index=False)

# 3) Exact duplicate rows: total rows minus distinct rows
dup_all = rows - scalar("SELECT COUNT(*) FROM (SELECT DISTINCT * FROM crs_raw)")
dup_2010 = rows_2010 - scalar("SELECT COUNT(*) FROM (SELECT DISTINCT * FROM crs_raw WHERE Year >= 2010)")
print(f"exact duplicate rows: all={dup_all:,}  2010+={dup_2010:,}")
con.close()
