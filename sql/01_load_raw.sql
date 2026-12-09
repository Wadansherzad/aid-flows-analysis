-- 01_load_raw.sql
-- Registers the raw OECD CRS Parquet file in DuckDB as a VIEW.
-- A view stores no data: every query reads the Parquet file directly,
-- so we avoid copying 1.18 GB into the database (see docs/decisions.md D5).
-- Path is relative to the project root (run scripts from there).

CREATE OR REPLACE VIEW crs_raw AS
SELECT *
FROM read_parquet('data/raw/crs/CRS.parquet');
