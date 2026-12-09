-- 05_donors_sectors.sql  (Step 6b)
-- Who gives to fragile states / Afghanistan, and for what, before vs after 2021.
-- Same periods as 04_trends.sql (D8): 2018-2020 before, 2022-2024 after.
-- Amounts: disbursements, USD millions, constant prices. Writes CSVs to results/tables/.

-- Helper view: every row tagged with scope, period and broad sector group (decision D9).
CREATE OR REPLACE VIEW tagged_2010_24 AS
SELECT
    year, donor_name, disbursement_usd_m,
    CASE WHEN recipient_iso3 = 'AFG' THEN 'Afghanistan'
         WHEN is_fragile             THEN 'Other fragile'
         ELSE 'Non-fragile' END                                         AS scope,
    CASE WHEN year BETWEEN 2018 AND 2020 THEN 'before'
         WHEN year BETWEEN 2022 AND 2024 THEN 'after' END               AS period,
    -- DAC sector codes: first digit(s) give the broad area (e.g. 7xx = humanitarian).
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
         ELSE 'Other / unallocated' END                                 AS sector_group
FROM crs_analysis;

-- T3: top 10 donors per scope (Afghanistan, all fragile) by total 2010-2024,
-- with average yearly amount before/after 2021. Divide by 3 = number of years per period.
CREATE OR REPLACE VIEW t3_top_donors AS
WITH scoped AS (
    SELECT 'Afghanistan' AS scope, * EXCLUDE (scope) FROM tagged_2010_24 WHERE scope = 'Afghanistan'
    UNION ALL
    SELECT 'All fragile' AS scope, * EXCLUDE (scope) FROM tagged_2010_24 WHERE scope <> 'Non-fragile'
),
by_donor AS (
    SELECT scope, donor_name,
           SUM(disbursement_usd_m)                                       AS total_2010_24,
           SUM(disbursement_usd_m) FILTER (WHERE period = 'before') / 3  AS avg_before,
           SUM(disbursement_usd_m) FILTER (WHERE period = 'after')  / 3  AS avg_after
    FROM scoped
    GROUP BY scope, donor_name
)
SELECT scope,
       ROW_NUMBER() OVER (PARTITION BY scope ORDER BY total_2010_24 DESC) AS rank,
       donor_name,
       ROUND(total_2010_24, 0)                                    AS total_2010_24_usd_m,
       ROUND(100 * total_2010_24 / SUM(total_2010_24) OVER (PARTITION BY scope), 1) AS share_pct,
       ROUND(avg_before, 1)                                       AS avg_before_2018_20,
       ROUND(avg_after, 1)                                        AS avg_after_2022_24,
       ROUND(100 * (avg_after / avg_before - 1), 1)               AS change_pct
FROM by_donor
QUALIFY rank <= 10          -- QUALIFY filters on a window function, like WHERE for ranks
ORDER BY scope, rank;

-- T4: sector mix per scope, before vs after: average yearly amount and share of the scope total.
CREATE OR REPLACE VIEW t4_sectors AS
WITH s AS (
    SELECT scope, sector_group,
           SUM(disbursement_usd_m) FILTER (WHERE period = 'before') / 3 AS avg_before,
           SUM(disbursement_usd_m) FILTER (WHERE period = 'after')  / 3 AS avg_after
    FROM tagged_2010_24
    WHERE scope IN ('Afghanistan', 'Other fragile')
    GROUP BY scope, sector_group
)
SELECT scope, sector_group,
       ROUND(avg_before, 1)                                                    AS avg_before_2018_20,
       ROUND(avg_after, 1)                                                     AS avg_after_2022_24,
       ROUND(100 * avg_before / SUM(avg_before) OVER (PARTITION BY scope), 1)  AS share_before_pct,
       ROUND(100 * avg_after  / SUM(avg_after)  OVER (PARTITION BY scope), 1)  AS share_after_pct,
       ROUND(share_after_pct - share_before_pct, 1)                            AS share_change_pp
FROM s
ORDER BY scope, avg_before DESC;

COPY (SELECT * FROM t3_top_donors) TO 'results/tables/t3_top_donors.csv'      (HEADER, DELIMITER ',');
COPY (SELECT * FROM t4_sectors)    TO 'results/tables/t4_sectors_2021.csv'    (HEADER, DELIMITER ',');
