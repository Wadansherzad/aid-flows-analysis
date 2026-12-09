-- 02_clean.sql
-- Builds the cleaned analysis table from crs_raw and writes it to Parquet.
-- Each cleaning rule (R1-R5) is one step; counts after each step are checked
-- in notebooks/clean_crs.py and documented in docs/data_quality.md.

COPY (
    WITH
    -- R1: analysis period 2010-2024 (2025 is incomplete, see data_quality.md)
    r1 AS (SELECT * FROM crs_raw WHERE year BETWEEN 2010 AND 2024),

    -- R2: ODA only = category 10 (ODA grants, ODA loans, ODA equity).
    --     Drops Other Official Flows and private flows: they are not "aid".
    r2 AS (SELECT * FROM r1 WHERE category = 10),

    -- R3: country recipients only = a 3-letter ISO code (e.g. AFG).
    --     Drops 25 "regional"/"unspecified" recipients that are not countries.
    r3 AS (SELECT * FROM r2 WHERE regexp_matches(de_recipientcode, '^[A-Z]{3}$')),

    -- R4: drop exact duplicate rows (identical in ALL 102 columns).
    --     DISTINCT runs on all columns BEFORE we drop any, so rows that only
    --     look alike in the kept columns are not removed by mistake.
    r4 AS (SELECT DISTINCT * FROM r3),

    -- R5: drop rows with no money at all (both commitment and disbursement missing).
    r5 AS (SELECT * FROM r4
           WHERE usd_commitment_defl IS NOT NULL OR usd_disbursement_defl IS NOT NULL)

    -- Keep only the columns the analysis needs, with clearer names.
    -- Amounts: USD millions, constant prices (inflation-adjusted). Negatives kept (repayments).
    SELECT
        year,
        crs_id,
        donor_code, donor_name, agency_name,
        bi_multi,
        recipient_code,
        de_recipientcode       AS recipient_iso3,
        recipient_name, region_name, incomegroup_name,
        flow_code, flow_name,
        sector_code, sector_name, purpose_code, purpose_name,
        channel_code, channel_name, parent_channel_code,
        usd_commitment_defl    AS commitment_usd_m,
        usd_disbursement_defl  AS disbursement_usd_m,
        project_title
    FROM r5
) TO 'data/processed/crs_clean.parquet' (FORMAT parquet, COMPRESSION zstd);

-- Register the cleaned file as a view for later queries.
CREATE OR REPLACE VIEW crs_clean AS
SELECT * FROM read_parquet('data/processed/crs_clean.parquet');
