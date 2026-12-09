# Data quality report: OECD CRS (Step 4)

**Date:** 2026-12-08 · **Source:** data/raw/crs/CRS.parquet (see decisions D4) · **Loaded as:** DuckDB view `crs_raw` in data/processed/aid.duckdb (sql/01_load_raw.sql, decision D5)
**Reproduce:** `python notebooks/profile_raw.py` (writes the per-column profile to data/processed/profile_columns.csv)

## 1. Shape
| Check | Result |
|---|---|
| Rows (all years, 1973–2025) | 6,258,380 |
| Rows 2010+ (analysis scope) | 4,342,529 |
| Columns | 102 (37 INTEGER, 31 DOUBLE, 29 VARCHAR, 5 DATE) |
| Unit of amounts | USD **millions**; `_defl` columns = constant prices (inflation-adjusted) |

## 2. Missing values (all years)
- 14 columns are complete; 51 columns are >50% empty, 23 are >90% empty (mostly loan terms, private-sector and policy-marker fields, which only apply to some flows).
- **Key columns are almost complete:** year, donor, recipient, purpose, flow type: 0% missing; sector 0.11%; region / income group 0.83%.
- **Amounts (2010+):** `usd_disbursement_defl` 7.05% missing, `usd_commitment_defl` 22.7% missing. A row often has a commitment *or* a disbursement, not both, so missing ≠ zero.

## 3. Duplicates
- **1,158 exact duplicate rows** (all 102 columns identical) in 1,118 groups, years 2012–2024; none before 2010.
- Value impact is small: $283M extra disbursements vs. $5,472bn total 2010+ (0.005%). 8 groups concern Afghanistan.
- There is no guaranteed unique row ID (`crs_id` is 0.23% missing and repeats across years), so identical rows *could* be legitimate separate entries. → Decide in Step 5 (planned: drop exact duplicates, document it).

## 4. Values and categories (2010+)
- **Negative disbursements:** 9,714 rows, total −$4.2bn. These are normal in CRS (repayments, corrections, cancellations); keep them so totals net correctly.
- **Flow types:** ODA Grants 3.55M rows ($3,214bn), ODA Loans 0.41M ($815bn), Other Official Flows 0.21M ($1,270bn), private flows / PSI / equity ~0.17M ($172bn). → Analysis of "aid" should use ODA only (grants + loans); decide in Step 5.
- **Non-country recipients:** e.g. "Bilateral, unspecified" (485k rows), regional codes ("South of Sahara, regional" 68k, …). They are not countries → exclude from country-level analysis.
- **Afghanistan:** 1,935–3,467 rows per year 2010–2024; disbursements fall from $7.75bn (2010) to $5.07bn (2021) to $2.33bn (2024), constant USD.

## 5. Flags ⚠️
1. **Largest single row:** United States 2024, $20bn, Other Official Flows, recipient "Bilateral, unspecified". Plausible as a large official loan, but an outlier; excluded anyway if we keep ODA and country recipients only.
2. **2025 is incomplete** (12,448 rows in total; 80 for Afghanistan) → exclude from trends.
3. **Recent years may be revised:** 2023–2024 data is often updated by donors later; note as a limitation.
4. **No "fragile state" flag in CRS.** → Solved in Step 5b with the OECD States of Fragility 2025 list (section 7).
5. **Text encoding** is valid UTF-8 (e.g. "Türkiye"); it only looks broken in the Windows terminal.
6. **Power BI showed a "(Blank)" donor** (≈ $3.6bn in 2015, $10.8bn in 2020, $6.4bn in 2024) = **Türkiye**. The CSVs are correct (all 324,944 fact rows match `dim_donor`); Power BI read `fact_aid.csv` as Windows-1252 instead of UTF-8, so the name didn't match. Fix: File Origin = 65001 UTF-8 (see decisions D12).
7. **Türkiye only appears from 2015** in our CRS download (16,169 rows, 2015–2024; none 2010–2014 under any spelling). Its line in Power BI starts in 2015 for that reason, not because of a bug. Treat it as a coverage limitation: comparisons before and after 2021 are unaffected, but don't compare Türkiye's 2010–14 aid with later years.

## 6. Cleaning rules (Step 5a) → data/processed/crs_clean.parquet
SQL: sql/02_clean.sql · runner with stepwise counts: notebooks/clean_crs.py · disbursements in constant USD

| Rule | What | Rows after | Dropped | Disbursements after |
|---|---|---|---|---|
| R0 | Raw file | 6,258,380 | – | $7,303bn |
| R1 | Years 2010–2024 (2025 incomplete) | 4,330,081 | 1,928,299 | $5,463bn |
| R2 | ODA only (`category = 10`: grants, loans, equity) | 3,965,666 | 364,415 | $4,051bn |
| R3 | Country recipients only (3-letter ISO code) | 3,186,520 | 779,146 | $2,331bn |
| R4 | Exact duplicates (all 102 columns) | 3,185,809 | 711 | $2,331bn |
| R5 | Rows with no commitment and no disbursement | 3,043,420 | 142,389 | $2,331bn |

- Output: 3,043,420 rows, 23 columns, 153 countries, 116 MB (git-ignored). Row count matches R5; no null donor or sector; 2.18% of rows have a commitment but no disbursement.
- ⚠️ R3 removes 42% of ODA value ($1.7tn). This is expected: it is aid not tied to one country (in-donor refugee costs, administration, regional programmes). Results are therefore "country-allocable ODA", which is the standard basis for comparing recipients.
- 68 rows look identical in the 23 kept columns but differ in dropped columns (e.g. descriptions) → legitimate, kept.
- Only 711 of the 1,158 duplicates from section 3 remain to drop after R1–R3; the rest were already removed by earlier rules.

## 7. Fragile-states flag (Step 5b) → view `crs_analysis`
Source: OECD *States of Fragility 2025*, Infographic 2.2 data (StatLink https://stat.link/8zp963) → data/reference/fragile_states_2025.csv (notebooks/build_fragile_list.py); flag added in sql/03_fragile_flag.sql (rule R6, decision D7).
- List: 61 contexts (366 rows = 61 × 6 dimensions, as expected). All 61 matched a CRS country: 48 by identical name, 13 after removing "(the)" or using 5 name aliases (e.g. "Iran (Islamic Republic of)" → "Iran").
- Join check: crs_analysis has 3,043,420 rows = crs_clean (no rows lost or duplicated); 61 fragile countries, 1,547,950 rows; Afghanistan flagged.
- Fragile contexts receive 57.8% of country-allocable ODA disbursements 2010–2024 (60.9% in 2010, 60.3% in 2021, 50.7% in 2022).
- ⚠️ The drop in 2022 is likely the aid surge to Ukraine (not on the fragile list), not a cut to fragile states: in USD, fragile states still received $98.8bn in 2022 vs $104.7bn in 2021. → check in Step 6.
- Limitation: the 2025 list is applied to all years (some countries were not fragile in 2010, and vice versa). Extreme vs high level is not in the data file, so only a yes/no flag is used.
- Sample for GitHub: data/sample/crs_sample.parquet, 20,000 random rows (seed 42), 0.9 MB.
