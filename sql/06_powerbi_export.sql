-- 06_powerbi_export.sql  (Step 8)
-- Star schema for Power BI (decision D11): one aggregated fact table + 4 small dimension tables.
-- Grain of the fact table: one row per year x donor x recipient x sector group.
-- Amounts: disbursements, USD millions, constant prices, 2010-2024 (2025 incomplete, D4).
-- Writes CSVs to dashboard/data/.

-- Broad sector groups: same CASE as 05_donors_sectors.sql (D9), so dashboard = analysis.
CREATE OR REPLACE VIEW pbi_base AS
SELECT
    year, donor_name, recipient_iso3, disbursement_usd_m,
    CASE WHEN sector_code BETWEEN 700 AND 799 THEN 'Humanitarian'
         WHEN sector_code BETWEEN 150 AND 159 THEN 'Governance & security'
         WHEN sector_code BETWEEN 120 AND 139 THEN 'Health & population'
         WHEN sector_code BETWEEN 110 AND 119 THEN 'Education'
         WHEN sector_code BETWEEN 140 AND 199 THEN 'Water & other social'
         WHEN sector_code BETWEEN 200 AND 299 THEN 'Economic infrastructure'
         WHEN sector_code BETWEEN 300 AND 399 THEN 'Production (agri, industry)'
         WHEN sector_code BETWEEN 400 AND 499 THEN 'Multisector'
         WHEN sector_code BETWEEN 500 AND 599 THEN 'Budget & food support'
         WHEN sector_code BETWEEN 600 AND 699 THEN 'Debt relief'
         ELSE 'Other / unallocated' END AS sector_group
FROM crs_analysis
WHERE year BETWEEN 2010 AND 2024
  -- 66k commitment-only rows have no disbursement: they add $0 to totals, so drop them
  -- (otherwise ~5k fact rows would be NULL).
  AND disbursement_usd_m IS NOT NULL;

-- FACT: sum the 3M rows down to ~325k (324,944). Only this aggregate leaves DuckDB.
CREATE OR REPLACE VIEW fact_aid AS
SELECT year, donor_name, recipient_iso3, sector_group,
       ROUND(SUM(disbursement_usd_m), 4) AS disbursement_usd_m
FROM pbi_base
GROUP BY ALL;

-- DIM recipient: name, region, fragile flag and the 3-way scope used in the analysis.
-- ANY_VALUE: one name/region per ISO3 (checked 1:1 in the Python runner).
CREATE OR REPLACE VIEW dim_recipient AS
SELECT recipient_iso3,
       ANY_VALUE(recipient_name) AS recipient_name,
       ANY_VALUE(region_name)    AS region_name,
       BOOL_OR(is_fragile)       AS is_fragile,
       CASE WHEN recipient_iso3 = 'AFG' THEN 'Afghanistan'
            WHEN BOOL_OR(is_fragile)    THEN 'Other fragile'
            ELSE 'Non-fragile' END AS scope
FROM crs_analysis
GROUP BY recipient_iso3;

-- DIM donor: one row per donor name (key used in all earlier analysis).
CREATE OR REPLACE VIEW dim_donor AS
SELECT DISTINCT donor_name FROM fact_aid;

-- DIM sector: group name + sort order so charts show groups in a fixed order.
CREATE OR REPLACE VIEW dim_sector AS
SELECT * FROM (VALUES
    ('Humanitarian', 1), ('Governance & security', 2), ('Health & population', 3),
    ('Education', 4), ('Water & other social', 5), ('Economic infrastructure', 6),
    ('Production (agri, industry)', 7), ('Multisector', 8), ('Budget & food support', 9),
    ('Debt relief', 10), ('Other / unallocated', 11)
) AS t(sector_group, sort_order);

-- DIM year: period labels from D8 (2018-20 before, 2021 transition, 2022-24 after).
CREATE OR REPLACE VIEW dim_year AS
SELECT y AS year,
       CASE WHEN y BETWEEN 2018 AND 2020 THEN 'Before (2018-20)'
            WHEN y = 2021                THEN 'Transition (2021)'
            WHEN y BETWEEN 2022 AND 2024 THEN 'After (2022-24)'
            ELSE 'Earlier (2010-17)' END AS period
FROM range(2010, 2025) AS t(y);

COPY (SELECT * FROM fact_aid ORDER BY ALL)      TO 'dashboard/data/fact_aid.csv'      (HEADER, DELIMITER ',');
COPY (SELECT * FROM dim_recipient ORDER BY ALL) TO 'dashboard/data/dim_recipient.csv' (HEADER, DELIMITER ',');
COPY (SELECT * FROM dim_donor ORDER BY ALL)     TO 'dashboard/data/dim_donor.csv'     (HEADER, DELIMITER ',');
COPY (SELECT * FROM dim_sector ORDER BY 2)      TO 'dashboard/data/dim_sector.csv'    (HEADER, DELIMITER ',');
COPY (SELECT * FROM dim_year ORDER BY 1)        TO 'dashboard/data/dim_year.csv'      (HEADER, DELIMITER ',');
