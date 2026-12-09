-- 04_trends.sql  (Step 6a)
-- Trends in ODA disbursements (USD millions, constant prices) to fragile states,
-- and the before/after-2021 comparison (decision D8).
-- Reads view crs_analysis (sql/03_fragile_flag.sql). Writes small CSVs to results/tables/.

-- T1: one row per year. FILTER sums only the rows matching the condition.
CREATE OR REPLACE VIEW t1_yearly AS
SELECT
    year,
    SUM(disbursement_usd_m)                                         AS total_usd_m,
    SUM(disbursement_usd_m) FILTER (WHERE is_fragile)               AS fragile_usd_m,
    SUM(disbursement_usd_m) FILTER (WHERE NOT is_fragile)           AS non_fragile_usd_m,
    SUM(disbursement_usd_m) FILTER (WHERE recipient_iso3 = 'AFG')   AS afghanistan_usd_m,
    ROUND(100 * fragile_usd_m / total_usd_m, 1)                     AS fragile_share_pct,
    ROUND(100 * afghanistan_usd_m / fragile_usd_m, 1)               AS afg_share_of_fragile_pct
FROM crs_analysis
GROUP BY year
ORDER BY year;

-- T2: average yearly disbursement per period and recipient group.
-- Periods: 2018-2020 = before the Taliban takeover (Aug 2021), 2021 = transition year,
-- 2022-2024 = after. 3-year averages smooth out single-year spikes.
CREATE OR REPLACE VIEW t2_periods AS
WITH tagged AS (
    SELECT
        CASE WHEN year BETWEEN 2018 AND 2020 THEN '1_before_2018_20'
             WHEN year = 2021                THEN '2_transition_2021'
             WHEN year BETWEEN 2022 AND 2024 THEN '3_after_2022_24' END   AS period,
        CASE WHEN recipient_iso3 = 'AFG' THEN 'Afghanistan'
             WHEN is_fragile             THEN 'Other fragile'
             ELSE 'Non-fragile' END                                       AS grp,
        year, disbursement_usd_m
    FROM crs_analysis
    WHERE year >= 2018
),
avg_by_period AS (
    SELECT grp, period,
           SUM(disbursement_usd_m) / COUNT(DISTINCT year) AS avg_yearly_usd_m
    FROM tagged
    GROUP BY grp, period
)
-- PIVOT-style: one row per group, periods side by side, plus % change after vs before.
SELECT
    grp AS recipient_group,
    ROUND(MAX(avg_yearly_usd_m) FILTER (WHERE period = '1_before_2018_20'), 1)  AS before_2018_20,
    ROUND(MAX(avg_yearly_usd_m) FILTER (WHERE period = '2_transition_2021'), 1) AS transition_2021,
    ROUND(MAX(avg_yearly_usd_m) FILTER (WHERE period = '3_after_2022_24'), 1)   AS after_2022_24,
    ROUND(100 * (after_2022_24 / before_2018_20 - 1), 1)                        AS change_pct
FROM avg_by_period
GROUP BY grp
ORDER BY before_2018_20 DESC;

COPY (SELECT * FROM t1_yearly)  TO 'results/tables/t1_yearly_trend.csv'   (HEADER, DELIMITER ',');
COPY (SELECT * FROM t2_periods) TO 'results/tables/t2_before_after_2021.csv' (HEADER, DELIMITER ',');
