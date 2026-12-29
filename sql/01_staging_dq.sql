-- 01_staging_dq.sql
-- Stage Chicago food inspections and record data-quality checks.
-- Input view: raw_inspections (all columns as text).

CREATE OR REPLACE TABLE inspections AS
SELECT
    inspection_id,
    NULLIF(TRIM(dba_name), '') AS dba_name,
    NULLIF(TRIM(aka_name), '') AS aka_name,
    NULLIF(TRIM(license_), '') AS license_raw,
    CASE
        WHEN NULLIF(TRIM(license_), '') IS NULL THEN NULL
        WHEN TRIM(license_) = '0' THEN NULL
        ELSE TRIM(license_)
    END AS license_id,
    COALESCE(NULLIF(TRIM(facility_type), ''), 'Unspecified') AS facility_type,
    COALESCE(NULLIF(TRIM(risk), ''), 'Unspecified') AS risk,
    NULLIF(TRIM(address), '') AS address,
    NULLIF(TRIM(zip), '') AS zip,
    CAST(inspection_date AS DATE) AS inspection_date,
    COALESCE(NULLIF(TRIM(inspection_type), ''), 'Unspecified') AS inspection_type,
    COALESCE(NULLIF(TRIM(results), ''), 'Unspecified') AS results,
    TRY_CAST(latitude AS DOUBLE) AS latitude,
    TRY_CAST(longitude AS DOUBLE) AS longitude,
    CASE
        WHEN COALESCE(NULLIF(TRIM(results), ''), '') IN ('Pass', 'Pass w/ Conditions', 'Fail') THEN TRUE
        ELSE FALSE
    END AS is_evaluated,
    CASE WHEN COALESCE(NULLIF(TRIM(results), ''), '') = 'Fail' THEN TRUE ELSE FALSE END AS is_fail,
    CASE
        WHEN LOWER(COALESCE(inspection_type, '')) LIKE '%re-inspection%' THEN TRUE
        ELSE FALSE
    END AS is_reinspection,
    CASE
        WHEN COALESCE(NULLIF(TRIM(inspection_type), ''), '') IN ('Complaint', 'Short Form Complaint') THEN TRUE
        ELSE FALSE
    END AS is_complaint
FROM raw_inspections;

CREATE OR REPLACE TABLE dq_checks AS
SELECT 'rows_loaded' AS check_name, COUNT(*)::BIGINT AS result_value,
       'One row per inspection record' AS treatment
FROM inspections
UNION ALL
SELECT 'duplicate_inspection_id', (COUNT(*) - COUNT(DISTINCT inspection_id))::BIGINT,
       'None expected; inspection_id is the record key'
FROM inspections
UNION ALL
SELECT 'missing_inspection_date', COUNT(*) FILTER (WHERE inspection_date IS NULL)::BIGINT,
       'None expected'
FROM inspections
UNION ALL
SELECT 'outside_2023_2025', COUNT(*) FILTER (
           WHERE inspection_date < DATE '2023-01-01' OR inspection_date > DATE '2025-12-31'
       )::BIGINT,
       'None expected; scope filter holds'
FROM inspections
UNION ALL
SELECT 'missing_license', COUNT(*) FILTER (WHERE license_raw IS NULL)::BIGINT,
       'Excluded from license-level follow-up and repeat-fail counts'
FROM inspections
UNION ALL
SELECT 'license_zero', COUNT(*) FILTER (WHERE license_raw = '0')::BIGINT,
       'Treated as no usable license; excluded from license-level follow-up'
FROM inspections
UNION ALL
SELECT 'missing_facility_type', COUNT(*) FILTER (WHERE facility_type = 'Unspecified')::BIGINT,
       'Kept as Unspecified'
FROM inspections
UNION ALL
SELECT 'risk_missing_or_all', COUNT(*) FILTER (WHERE risk IN ('Unspecified', 'All'))::BIGINT,
       'Kept; excluded from risk comparisons'
FROM inspections
UNION ALL
SELECT 'missing_zip', COUNT(*) FILTER (WHERE zip IS NULL)::BIGINT,
       'Kept; zip is not used in KPIs'
FROM inspections
UNION ALL
SELECT 'same_license_same_day_groups', COUNT(*)::BIGINT,
       'Groups where one usable license has more than one inspection on the same date'
FROM (
    SELECT license_id, inspection_date
    FROM inspections
    WHERE license_id IS NOT NULL
    GROUP BY license_id, inspection_date
    HAVING COUNT(*) > 1
)
UNION ALL
SELECT 'same_license_same_day_conflicting_results', COUNT(*)::BIGINT,
       'Same-day groups with more than one distinct result; follow-up outcome is treated as ambiguous'
FROM (
    SELECT license_id, inspection_date
    FROM inspections
    WHERE license_id IS NOT NULL
    GROUP BY license_id, inspection_date
    HAVING COUNT(*) > 1 AND COUNT(DISTINCT results) > 1
);
