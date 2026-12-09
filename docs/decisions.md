# Design Decisions

A log of important choices and why they were made, written so each one can be explained in an interview.

---

## D1. DuckDB instead of pandas for the main data processing
**Date:** 2026-12-07

**Decision:** Load, clean and aggregate the CRS data with DuckDB (SQL). Only small, aggregated results go into pandas.

**Why:**
- The CRS dataset has millions of rows and several GB of CSV. pandas loads everything into memory (RAM) at once, which is slow and can crash a normal laptop.
- DuckDB is an *analytical* database that runs inside Python with no server to set up. It reads CSV/Parquet files directly, processes data in chunks, and uses all CPU cores.
- SQL is the standard language for data analysts and shows a skill employers look for. The `.sql` files also document each transformation openly.

**Alternatives considered:** pandas (memory limits), PostgreSQL (needs server installation, overkill for one analyst), Spark (built for clusters, too complex here).

---

## D2. Parquet as the storage format for processed data
**Date:** 2026-12-07

**Decision:** Store cleaned data as Parquet files instead of CSV.

**Why:**
- **Smaller:** Parquet is compressed, often 5–10× smaller than CSV.
- **Faster:** it stores data by column, so a query that needs only 3 of 90 columns reads only those 3.
- **Keeps data types:** numbers stay numbers and dates stay dates. A CSV turns everything into text that must be parsed again on every read.
- Power BI, DuckDB, pandas and most cloud tools can read it.

---

## D3. Raw data is never committed to Git
**Date:** 2026-12-07

**Decision:** `data/raw` and `data/processed` are excluded in `.gitignore`. A small sample goes in `data/sample`.

**Why:** GitHub rejects files over 100 MB and Git is not designed for large binary data. The raw data can be downloaded again from the OECD, and the README will explain how. The sample lets reviewers run the code without downloading gigabytes.

## D4 – Data source: OECD CRS full bulk file (CRS.parquet), manual download (2026-12-08)
- **Source:** https://webfs-dcd.oecd.org/files/dotStat/DSD_CRS/CRS.parquet (link from the OECD SDMX dataflow DSD_CRS@DF_CRS). 1.18 GB, 6,258,380 rows, 102 columns, years 1973–2025.
- **Why the full file:** all donors, recipients and sectors in one Parquet file, with names next to codes (the "reduced" file has codes only). DuckDB queries it directly.
- **Why manual:** the OECD file server blocks scripted downloads (HTTP 403), so the file is downloaded in a browser and saved to data/raw/crs/.
- **Caveat:** 2025 has only 12,448 rows (incomplete/preliminary) → exclude 2025 or flag it in the analysis.

## D5 – Load CRS into DuckDB as a view, not a copied table (2026-12-08)
- **Decision:** data/processed/aid.duckdb holds a VIEW `crs_raw` over data/raw/crs/CRS.parquet (sql/01_load_raw.sql).
- **Why:** no 1.18 GB copy on disk; DuckDB reads Parquet fast (full duplicate scan ~6 s). Cleaned tables in Step 5 will be materialised as smaller Parquet files.
- **Note:** DuckDB 2.0 needs each query result fully fetched (`fetchall()`) before the next query on the same connection; the scripts use a `scalar()` helper for this.

## D6 – Cleaning scope: ODA to countries, 2010–2024, constant USD (2026-12-08)
- **Decision:** keep `category = 10` (ODA), country recipients (ISO3 code), 2010–2024; drop exact duplicates and rows without any amount; use `usd_disbursement_defl` (constant prices) as the main measure.
- **Why:** "aid" = ODA by OECD definition; country-level comparison needs country recipients; constant prices make years comparable; disbursements show money actually paid out (commitments are promises).
- **Trade-off:** excludes regional/unspecified ODA (42% of ODA value), so totals are lower than headline ODA figures.

## D7 – Fragile states = OECD States of Fragility 2025 list, fixed for all years (2026-12-08)
- **Decision:** a recipient is "fragile" if it is one of the 61 contexts with high or extreme fragility in States of Fragility 2025. Source: the data file behind Infographic 2.2 (StatLink https://stat.link/8zp963), stored as data/reference/fragile_states_2025.csv (committed, 61 rows).
- **Why:** it's the official OECD definition and the latest full edition. A fixed list compares the same countries over time, so changes in aid are not caused by countries entering or leaving the list. Year-by-year lists are only available from OECD on request by email.
- **Trade-off:** countries that became fragile recently are counted as fragile in 2010 too. The extreme vs high split is not in the data file → yes/no flag only.
- **How we got it:** oecd.org blocks scripts (403), but the report PDF (donorplatform.org copy) and the StatLink Excel downloaded fine. Both are saved in data/raw/fragility/ (git-ignored).

## D8 – Before/after 2021 = 3-year averages, 2021 as transition year (2026-12-08)
- **Decision:** compare average yearly disbursements 2018–2020 (before the Taliban takeover, Aug 2021) with 2022–2024 (after); 2021 is shown separately as a transition year. Groups: Afghanistan, other fragile, non-fragile. Results go to results/tables/*.csv (small aggregates, committed).
- **Why:** 3-year averages smooth single-year spikes; 2021 mixes both regimes, so it belongs to neither side; equal 3-year windows keep the comparison fair.
- **Caveat:** non-fragile ODA rises +59% after 2021, but this is almost all Ukraine (avg $2.0bn → $35.7bn/year). Excluding Ukraine, non-fragile is roughly flat (~+3%). Ukraine must be called out in charts.

## D9 – Broad sector groups from DAC sector codes (2026-12-08)
- **Decision:** group the 3-digit DAC `sector_code` into 11 broad groups in SQL (sql/05_donors_sectors.sql), e.g. 7xx = Humanitarian, 15x = Governance & security, 12x–13x = Health & population, 2xx = Economic infrastructure.
- **Why:** ~40 sector codes are too many for charts; the DAC code hierarchy is the official structure, so the grouping is transparent and reproducible. Only 2.4% of fragile ODA falls into "Other / unallocated".
- **Caveats for interpretation:** (1) Türkiye is the #4 donor to fragile states because it reports the cost of hosting Syrian refugees as humanitarian ODA to Syria (a known CRS reporting practice), so this is not cash sent to Syria. (2) Donor names include multilaterals (IDA, EU Institutions, Global Fund), which partly pass on money from the same bilateral donors.

## D10 – Charts: static matplotlib from summary tables only (2026-12-08)
- **Decision:** notebooks/07_charts.ipynb reads only results/tables/*.csv and saves 5 PNGs to results/charts/. Before/after comparisons use dumbbell charts (grey = 2018–20, blue = 2022–24); sector panels share one x-scale.
- **Why:** no raw data in the notebook (rule 4); PNGs can go straight into the README; Power BI handles interactivity later. One fixed colour meaning across charts, from a colour-blind-safe palette.
- **Lesson:** a check in the notebook showed fragile-state aid grew 2010–2018 (+36%) and then plateaued, not "flat all period"; interpretations are written from printed numbers, not memory.

## D11 – Power BI: star schema of aggregated CSVs (2026-12-08)
- **Decision:** sql/06_powerbi_export.sql writes dashboard/data/: `fact_aid` (year × donor × recipient × sector group, 324,944 rows, 15 MB) + dims `dim_year` (period labels), `dim_donor`, `dim_recipient` (fragile flag, scope), `dim_sector` (sort order). Commitment-only rows (no disbursement, $0 effect) are dropped. DAX in dashboard/dax_measures.md.
- **Why:** Power BI never touches the 3M-row data (rule 4); star schema is the standard Power BI model and keeps DAX simple; sector CASE and periods copied from D8/D9 so the dashboard matches the analysis (checked: totals and AFG sector shares equal Step 6).

## D12 – Power BI: read CSVs as UTF-8; lessons from the Page 3 review (2026-12-08)
**Problem seen:** on the "Donors & sectors" page, a donor called **(Blank)** was in the top 3, and its line matched Türkiye exactly (≈ $3.6bn 2015, $10.8bn 2020, $6.4bn 2024). A DuckDB check showed the CSVs are fine: all 324,944 fact rows match a name in `dim_donor`, and there are no empty names.

**Why it happened: text encoding.** A file stores bytes, not letters. An *encoding* is the table that turns bytes into letters.
- In **UTF-8** (today's standard, and what DuckDB writes), plain letters A–Z take 1 byte, but "ü" takes **2 bytes**: `C3 BC`.
- In **Windows-1252** (the old Western-European Windows default), every byte is exactly one letter. Read this way, `C3` = "Ã" and `BC` = "¼", so "Türkiye" becomes **"TÃ¼rkiye"**.
- CSV files don't say which encoding they use, so Power BI *guesses* from the start of the file. The first rows of `fact_aid.csv` are plain A–Z (Adaptation Fund, African Development Bank…), so the guess was Windows-1252. `dim_donor.csv` is small and its "ü" is seen early, so it was read correctly as UTF-8.
- A relationship joins on the **exact text**: "TÃ¼rkiye" (fact) ≠ "Türkiye" (dim). Fact rows with no match in the dimension are shown under **(Blank)**. Nothing was lost: the totals stayed correct, but the label was wrong.

**Why setting File Origin = 65001: Unicode (UTF-8) works:** it stops the guessing and tells Power BI the real encoding, so `C3 BC` is decoded back to "ü" and both tables hold the same "Türkiye". (65001 is the Windows code number for UTF-8; 1252 is the Western one.) Set it for every CSV that holds names (fact_aid, dim_donor, dim_recipient) so they're all read the same way.

**How to avoid it in future:** (1) always check for "(Blank)" in a slicer or chart: it means a relationship key doesn't match; (2) read CSVs with an explicit encoding instead of relying on auto-detection; (3) Parquet files avoid the problem because they always store text as UTF-8 (Power BI can read Parquet too); (4) writing the CSV with a UTF-8 "BOM" (a 3-byte marker at the start) also lets tools detect UTF-8.

**Other fixes from the same review:**
- The KPI card "Avg per year 2022–24" showed −1.0% because it held the measure `Change After vs Before %` instead of **Avg Yearly After ($m)**. Lesson: when two cards show the same number, check which field each one holds.
- Page title was missing its closing ")".

**Interview line:** "A '(Blank)' donor appeared in Power BI. I checked the join in DuckDB, found every row matched, and traced it to an encoding mismatch: Power BI had read one CSV as Windows-1252, so 'Türkiye' didn't match. Setting UTF-8 explicitly fixed it."

## D13 – Insights & recommendations: only numbers from results tables (2026-12-08)
- **Decision:** docs/insights.md states 6 insights and 5 recommendations; every figure comes from results/tables/t1–t4 or a logged decision (Ukraine figures from D8). Derived figures (e.g. total ODA +21%, Afghanistan 2022→24 −48%) were recomputed from t1.
- **Why:** an employer must be able to trace each claim to a query; recommendations are written for a donor/NGO manager.
- **Caveat:** descriptive analysis only, so the text describes *what* changed, not proven causes.

## D14 – README and reproducibility fixes (2026-12-08)
- **Decision:** full README (question, findings, data coverage, tools, method, dashboard, limitations, reproduce steps). Added requirements.txt (pinned versions), and notebooks/build_fragile_list.py now also runs sql/03_fragile_flag.sql, checking that the row count is unchanged.
- **Why:** before this, the `crs_analysis` view existed only inside aid.duckdb (created by hand in Step 5b), so a fresh rerun would fail at Step 6. Re-running it gave the same counts (3,043,420 rows, 1,547,950 fragile) and the sample has 20,000 rows.

## D15 – AI use stated openly in README; CLAUDE.md kept out of Git (2026-12-09)
- **Decision:** README section "How I built this" says what I decided, that the SQL/Python/docs were written with an AI coding assistant (Claude Code) and checked by me, and that I built the Power BI dashboard by hand. CLAUDE.md (instructions for the assistant) is in .gitignore.
- **Why:** being open about AI use is safer and more credible than hiding it; CLAUDE.md is a working file, not project content, and reads badly out of context.
