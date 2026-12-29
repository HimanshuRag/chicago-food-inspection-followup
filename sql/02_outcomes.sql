-- 02_outcomes.sql
-- Outcome KPIs. Fail rate uses evaluated inspections only:
-- Pass, Pass w/ Conditions, and Fail.

CREATE OR REPLACE TABLE kpi_overall AS
SELECT
    COUNT(*) AS inspections,
    COUNT(DISTINCT inspection_id) AS distinct_inspection_id,
    COUNT(*) FILTER (WHERE is_evaluated) AS evaluated,
    COUNT(*) FILTER (WHERE results = 'Pass') AS pass,
    COUNT(*) FILTER (WHERE results = 'Pass w/ Conditions') AS pass_w_conditions,
    COUNT(*) FILTER (WHERE is_fail) AS fails,
    COUNT(*) FILTER (WHERE NOT is_evaluated) AS not_evaluated,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_fail) / COUNT(*), 2) AS fail_share_of_all_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_fail) / NULLIF(COUNT(*) FILTER (WHERE is_evaluated), 0), 2) AS fail_rate_evaluated_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE results = 'Pass') / COUNT(*), 2) AS pass_share_of_all_pct,
    COUNT(DISTINCT license_id) AS usable_licenses,
    COUNT(*) FILTER (WHERE license_id IS NULL) AS no_usable_license
FROM inspections;

CREATE OR REPLACE TABLE kpi_by_year AS
SELECT
    YEAR(inspection_date) AS year,
    COUNT(*) AS inspections,
    COUNT(*) FILTER (WHERE is_evaluated) AS evaluated,
    COUNT(*) FILTER (WHERE is_fail) AS fails,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_fail) / NULLIF(COUNT(*) FILTER (WHERE is_evaluated), 0), 2) AS fail_rate_evaluated_pct
FROM inspections
GROUP BY 1
ORDER BY 1;

CREATE OR REPLACE TABLE kpi_by_month AS
SELECT
    STRFTIME(inspection_date, '%Y-%m') AS month,
    COUNT(*) AS inspections,
    COUNT(*) FILTER (WHERE is_evaluated) AS evaluated,
    COUNT(*) FILTER (WHERE is_fail) AS fails,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_fail) / NULLIF(COUNT(*) FILTER (WHERE is_evaluated), 0), 2) AS fail_rate_evaluated_pct
FROM inspections
GROUP BY 1
ORDER BY 1;

CREATE OR REPLACE TABLE kpi_by_result AS
SELECT
    results,
    COUNT(*) AS inspections,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_of_all_pct
FROM inspections
GROUP BY 1
ORDER BY inspections DESC, results;

CREATE OR REPLACE TABLE kpi_by_inspection_type AS
SELECT
    inspection_type,
    COUNT(*) AS inspections,
    COUNT(*) FILTER (WHERE is_evaluated) AS evaluated,
    COUNT(*) FILTER (WHERE is_fail) AS fails,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_fail) / NULLIF(COUNT(*) FILTER (WHERE is_evaluated), 0), 2) AS fail_rate_evaluated_pct
FROM inspections
GROUP BY 1
ORDER BY inspections DESC, inspection_type;

CREATE OR REPLACE TABLE kpi_by_risk AS
SELECT
    risk,
    COUNT(*) AS inspections,
    COUNT(*) FILTER (WHERE is_evaluated) AS evaluated,
    COUNT(*) FILTER (WHERE is_fail) AS fails,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_fail) / NULLIF(COUNT(*) FILTER (WHERE is_evaluated), 0), 2) AS fail_rate_evaluated_pct
FROM inspections
GROUP BY 1
ORDER BY inspections DESC, risk;

CREATE OR REPLACE TABLE kpi_by_facility AS
SELECT
    facility_type,
    COUNT(*) AS inspections,
    COUNT(*) FILTER (WHERE is_evaluated) AS evaluated,
    COUNT(*) FILTER (WHERE is_fail) AS fails,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_fail) / NULLIF(COUNT(*) FILTER (WHERE is_evaluated), 0), 2) AS fail_rate_evaluated_pct
FROM inspections
GROUP BY 1
HAVING COUNT(*) FILTER (WHERE is_evaluated) >= 300
ORDER BY fail_rate_evaluated_pct DESC, facility_type;

CREATE OR REPLACE TABLE kpi_complaint_share AS
SELECT
    COUNT(*) FILTER (WHERE is_fail) AS fails,
    COUNT(*) FILTER (WHERE is_fail AND is_complaint) AS complaint_fails,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_fail AND is_complaint) / NULLIF(COUNT(*) FILTER (WHERE is_fail), 0), 2) AS complaint_share_of_fails_pct,
    COUNT(*) FILTER (WHERE inspection_type = 'Complaint') AS complaint_inspections,
    COUNT(*) FILTER (WHERE inspection_type = 'Complaint' AND is_evaluated) AS complaint_evaluated,
    COUNT(*) FILTER (WHERE inspection_type = 'Complaint' AND is_fail) AS complaint_type_fails,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE inspection_type = 'Complaint' AND is_fail)
        / NULLIF(COUNT(*) FILTER (WHERE inspection_type = 'Complaint' AND is_evaluated), 0)
    , 2) AS complaint_fail_rate_pct,
    COUNT(*) FILTER (WHERE inspection_type = 'Canvass' AND is_evaluated) AS canvass_evaluated,
    COUNT(*) FILTER (WHERE inspection_type = 'Canvass' AND is_fail) AS canvass_fails,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE inspection_type = 'Canvass' AND is_fail)
        / NULLIF(COUNT(*) FILTER (WHERE inspection_type = 'Canvass' AND is_evaluated), 0)
    , 2) AS canvass_fail_rate_pct
FROM inspections;
