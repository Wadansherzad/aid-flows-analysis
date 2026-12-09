-- 03_fragile_flag.sql
-- Adds the fragile-states flag to the cleaned data (decision D7).
-- R6: is_fragile = TRUE if the recipient is one of the 61 contexts with high or extreme
--     fragility in OECD States of Fragility 2025. The same 2025 list is used for ALL years
--     (fixed definition), so trends compare the same group of countries over time.

CREATE OR REPLACE VIEW fragile_states AS
SELECT * FROM read_csv('data/reference/fragile_states_2025.csv', header = true);

-- LEFT JOIN keeps every CRS row; non-fragile countries get is_fragile = FALSE.
-- The list has one row per ISO3 code, so the join cannot duplicate rows.
CREATE OR REPLACE VIEW crs_analysis AS
SELECT c.*,
       (f.recipient_iso3 IS NOT NULL) AS is_fragile
FROM crs_clean c
LEFT JOIN fragile_states f USING (recipient_iso3);

-- Small sample for GitHub (rule 6): 20,000 random rows, same random pick every run (seed 42).
COPY (SELECT * FROM crs_analysis USING SAMPLE 20000 ROWS (reservoir, 42))
TO 'data/sample/crs_sample.parquet' (FORMAT parquet, COMPRESSION zstd);
