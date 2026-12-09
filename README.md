# Development Aid to Fragile States: Afghanistan and the Shift After 2021

An end-to-end data analysis of **3 million OECD aid records** (2010–2024), built with DuckDB, SQL, Python and Power BI.

## Question
**How did aid to fragile states, especially Afghanistan, change from 2010 to 2024, by donor and sector, and what changed after the Taliban takeover in August 2021?**

## Key findings
| | 2018–20 avg | 2022–24 avg | Change |
|---|---|---|---|
| Afghanistan | $4.8bn / year | $3.2bn / year | **−32%** |
| Other fragile states | $99.3bn | $99.8bn | +0.5% |
| Non-fragile countries | $60.6bn | $96.5bn | +59% (mostly Ukraine) |

1. **Fragile states got none of the growth in aid.** Their aid stayed flat (−1%) while total country aid rose 21%. Their share fell from 64% (2019) to 53% (2024). Most of the extra money went to Ukraine.
2. **Afghanistan has fallen every year since 2021**: $4.3bn (2022) → $3.2bn (2023) → $2.2bn (2024), compared with $7.6bn in 2010.
3. **In Afghanistan, aid moved from building a state to emergency help.** Humanitarian aid rose from 12% to 48% of the total, and governance & security fell from 36% to 7%. Health kept its funding.
4. **Development banks left Afghanistan.** The World Bank's IDA cut its aid by 89% and the Asian Development Bank by 37%. The US stayed the largest donor (−19%), and Japan was the only top-10 donor that increased (+11%).

Full insights and 5 recommendations for a donor or NGO manager: **[docs/insights.md](docs/insights.md)**.

**Reports (PDF):**
- 📊 [Findings report](docs/final/2_findings_report.pdf): question, data coverage, method, findings with charts, recommendations, limitations
- 🛠️ [Concepts & code guide](docs/final/1_concepts_code_guide.pdf): the tools and concepts, explained with the project's real SQL, Python and DAX
- 🎤 [Sharing & interview guide](docs/final/3_sharing_interview_guide.pdf): how to present the project, with likely interview questions

![Fragile vs non-fragile](results/charts/c1_fragile_vs_nonfragile.png)
![Afghanistan trend](results/charts/c2_afghanistan_trend.png)
![Before vs after 2021](results/charts/c3_before_after_2021.png)
![Afghanistan sector shift](results/charts/c4_sector_shift.png)
![Afghanistan donors](results/charts/c5_afghanistan_donors.png)

## Data
- **OECD Creditor Reporting System (CRS)**, full bulk file `CRS.parquet` (1.18 GB, 6.26M rows, 102 columns, 1973–2025), from the [OECD file server](https://webfs-dcd.oecd.org/files/dotStat/DSD_CRS/CRS.parquet).
- **Fragile states:** the 61 contexts with high or extreme fragility in the OECD *States of Fragility 2025* report ([StatLink data](https://stat.link/8zp963)). The list is in [data/reference/fragile_states_2025.csv](data/reference/fragile_states_2025.csv).

**Coverage after cleaning:** 3,043,420 rows, 153 recipient countries (61 fragile), 2010–2024, total **$2,331bn**.

| Included | Excluded, and why |
|---|---|
| ODA (official development assistance) | Other official flows and private flows: not "aid" by the OECD definition |
| Aid to individual countries | Regional / unspecified aid (42% of ODA value): it can't be assigned to one country |
| 2010–2024 | 2025: incomplete (only 12k rows) |
| Disbursements at constant prices | Commitments: promises, not money actually paid out |
| | 1,158 exact duplicate rows (0.005% of value) |

## Tools and why
| Tool | Used for | Why |
|---|---|---|
| **DuckDB + SQL** | Loading, profiling, cleaning, analysis | Queries the 1.2 GB file directly on a laptop; the full data never goes into pandas |
| **Parquet** | Cleaned dataset | Columnar and compressed, so it's fast to read and much smaller than CSV |
| **Python (pandas, matplotlib)** | Validation checks and charts | Works only on small aggregated tables |
| **Jupyter** | Chart notebook | Puts each chart next to its interpretation |
| **Power BI + DAX** | Interactive 3-page dashboard | Star schema (1 fact table, 4 dimension tables) and 13 measures |

## Method
1. **Profile** the raw file with DuckDB: types, missing values, duplicates, outliers → [docs/data_quality.md](docs/data_quality.md)
2. **Clean** with SQL rules R1–R5, with row counts after each rule → [sql/02_clean.sql](sql/02_clean.sql)
3. **Flag fragile states** with the OECD 2025 list (the CRS has no fragility field) → [sql/03_fragile_flag.sql](sql/03_fragile_flag.sql)
4. **Analyse**: yearly trends, before vs after 2021 (3-year averages, with 2021 as a transition year), top donors, 11 sector groups → [sql/04_trends.sql](sql/04_trends.sql), [sql/05_donors_sectors.sql](sql/05_donors_sectors.sql)
5. **Validate** every step: groups sum to totals, no rows lost in joins, shares sum to 100%
6. **Visualise** in [notebooks/07_charts.ipynb](notebooks/07_charts.ipynb) and Power BI ([dashboard/](dashboard/), measures in [dashboard/dax_measures.md](dashboard/dax_measures.md))

Every design choice and its trade-off is logged in [docs/decisions.md](docs/decisions.md) (D1–D13).

## Dashboard
3 pages in [dashboard/aid-fragile-states.pbix](dashboard/aid-fragile-states.pbix) (Power BI Desktop, free):

**1. Overview:** KPIs ($bn), aid by recipient group, top 10 fragile recipients
![Dashboard: Overview](results/dashboard/p1_overview.png)

**2. Afghanistan:** before/after KPIs ($m), yearly trend, sector mix, top 10 donors
![Dashboard: Afghanistan](results/dashboard/p2_afghanistan.png)

**3. Donors & sectors:** fragile states only (locked page filter), sector shares, top donors, top 5 donors over time
![Dashboard: Donors & sectors](results/dashboard/p3_donors_sectors.png)

## How I built this
- **My decisions:** I set the question and decided the scope: ODA only, aid to individual countries, constant prices, the OECD 2025 fragility list, and a before/after comparison with 2021 as a transition year. Each decision and its trade-off is logged in [docs/decisions.md](docs/decisions.md).
- **AI-assisted code:** I used an AI coding assistant (Claude Code) to help write the SQL, the Python scripts and the documentation. I ran every step, reviewed the results and only moved on when the validation checks passed (row counts, totals, shares adding to 100%).
- **Dashboard built by hand:** I built the Power BI report myself: data model, relationships, DAX measures, three pages and layout. I also fixed problems found in review, e.g. a file-encoding error that showed Türkiye as "(Blank)", and a hidden slicer that I replaced with a locked page filter.

## Limitations
- **Descriptive, not causal:** the analysis shows *what* changed, not *why*.
- **Fixed fragility list:** the 2025 list is applied to all years, so countries that became fragile recently also count as fragile in 2010.
- **Country aid only:** regional and unspecified ODA is excluded, so totals are lower than headline ODA figures.
- **Recent years may be revised:** donors often update 2023–24 figures later.
- **Reporting quirks:** Türkiye reports its costs of hosting Syrian refugees as aid to Syria, and Türkiye is in the data only from 2015. Multilaterals (IDA, EU) partly pass on money from bilateral donors.

## How to reproduce
Requires Python 3.14 and about 1.5 GB of free disk space. Run all commands from the project folder.

1. `pip install -r requirements.txt`
2. Download `CRS.parquet` (link above) in a browser and save it as `data/raw/crs/CRS.parquet`. Scripted downloads are blocked (HTTP 403).
3. Download the *States of Fragility 2025* Infographic 2.2 Excel ([StatLink](https://stat.link/8zp963)) and save it as `data/raw/fragility/infographic_2_2.xlsx`.
4. Run the pipeline in this order:
   ```
   python notebooks/profile_raw.py            # load into DuckDB, profile
   python notebooks/clean_crs.py              # clean -> data/processed/crs_clean.parquet
   python notebooks/build_fragile_list.py     # fragile list + flag (view crs_analysis)
   python notebooks/analyse_trends.py         # -> results/tables/t1, t2
   python notebooks/analyse_donors_sectors.py # -> results/tables/t3, t4
   python notebooks/export_powerbi.py         # -> dashboard/data/*.csv
   ```
5. Open `notebooks/07_charts.ipynb` in Jupyter and run all cells to rebuild the charts.

**No download?** [data/sample/crs_sample.parquet](data/sample/crs_sample.parquet) has 20,000 random cleaned rows, which you can use to try the SQL. The result tables in `results/tables/` are committed.

## Project structure
```
data/raw/         original downloads (not in Git)
data/processed/   DuckDB database + cleaned Parquet (not in Git)
data/reference/   fragile-states list (in Git)
data/sample/      20k-row sample (in Git)
sql/              01–06: load, clean, fragile flag, analysis, Power BI export
notebooks/        Python pipeline scripts + chart notebook
results/          summary tables (CSV), charts (PNG), dashboard screenshots
dashboard/        Power BI file, star-schema CSVs, DAX measures
docs/             data quality, decisions, insights, progress log, final PDFs (docs/final)
```
