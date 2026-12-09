"""Step 5b: build the fragile-states reference list (decision D7).

Source: OECD States of Fragility 2025, Infographic 2.2 data (StatLink https://stat.link/8zp963),
saved as data/raw/fragility/infographic_2_2.xlsx. It lists the 61 contexts with high or extreme
fragility, rated 1 (severe) to 4 (low) on six dimensions.

What it does:
1. Reads the small Excel file (366 rows = 61 contexts x 6 dimensions).
2. Translates OECD names to CRS recipient names (strip " (the)", plus 5 aliases).
3. Looks up each country's ISO3 code in the cleaned CRS data and checks all 61 match.
4. Writes data/reference/fragile_states_2025.csv (61 rows, committed to Git).
"""
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/fragility/infographic_2_2.xlsx"
OUT = ROOT / "data/reference/fragile_states_2025.csv"

# OECD name (after removing " (the)") -> CRS recipient_name, where they differ
ALIASES = {
    "Congo (the Democratic Republic of the)": "Democratic Republic of the Congo",
    "Iran (Islamic Republic of)": "Iran",
    "Korea (the Democratic People's Republic of)": "Democratic People's Republic of Korea",
    "Tanzania, the United Republic of": "Tanzania",
    "Venezuela (Bolivarian Republic of)": "Venezuela",
}

# 1) Read the data block (header row is Excel row 8: dimension, country, Fragility, description)
raw = pd.read_excel(SRC, sheet_name="Sheet 1", header=None).iloc[8:, 9:13]
raw.columns = ["dimension", "sof_name", "level", "description"]
raw = raw.dropna(subset=["sof_name"])
assert len(raw) == 366 and raw.sof_name.nunique() == 61, "expected 61 contexts x 6 dimensions"

# One row per context; count dimensions rated 1 = "severe" (extra detail, not used for the flag)
fr = (raw.assign(severe=raw.level.eq(1))
         .groupby("sof_name", as_index=False).severe.sum()
         .rename(columns={"severe": "n_severe_dimensions"}))

# 2) Translate names: aliases first, then drop the trailing " (the)"
fr["recipient_name"] = fr.sof_name.map(ALIASES).fillna(fr.sof_name.str.replace(r" \(the\)$", "", regex=True))

# 3) Look up ISO3 codes from the cleaned CRS data (only 153 rows come back)
con = duckdb.connect(str(ROOT / "data/processed/aid.duckdb"), read_only=True)
codes = con.execute("SELECT DISTINCT recipient_name, recipient_iso3 FROM crs_clean").df()
con.close()
fr = fr.merge(codes, on="recipient_name", how="left")
unmatched = fr[fr.recipient_iso3.isna()].sof_name.tolist()
assert not unmatched, f"no CRS match for: {unmatched}"
assert fr.recipient_iso3.is_unique

# 4) Save
OUT.parent.mkdir(parents=True, exist_ok=True)
fr[["recipient_iso3", "recipient_name", "sof_name", "n_severe_dimensions"]] \
    .sort_values("recipient_name").to_csv(OUT, index=False, encoding="utf-8")
print(f"saved {len(fr)} fragile contexts, all matched to CRS ISO3 codes -> {OUT.relative_to(ROOT)}")

# 5) Add the fragile flag: run sql/03_fragile_flag.sql -> view crs_analysis (+ data/sample)
con = duckdb.connect(str(ROOT / "data/processed/aid.duckdb"))
con.execute(f"SET file_search_path='{ROOT.as_posix()}'").fetchall()
con.execute((ROOT / "sql/03_fragile_flag.sql").read_text()).fetchall()
n_all, n_fragile = con.execute(
    "SELECT COUNT(*), COUNT(*) FILTER (WHERE is_fragile) FROM crs_analysis").fetchall()[0]
n_clean = con.execute("SELECT COUNT(*) FROM crs_clean").fetchall()[0][0]
con.close()
assert n_all == n_clean, f"join changed row count: {n_clean} -> {n_all}"
print(f"crs_analysis: {n_all:,} rows (= crs_clean), {n_fragile:,} fragile rows")
