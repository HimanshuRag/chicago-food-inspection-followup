-- 03_followup.sql
-- Follow-up after a failed inspection.
-- A follow-up is the next later inspection date for the same usable license.
-- If that next date has more than one distinct result, the outcome is ambiguous.

CREATE OR REPLACE TABLE fail_followup AS
WITH fails AS (
    SELECT inspection_id, license_id, inspection_date, inspection_type, risk, facility_type, dba_name
    FROM inspections
    WHERE is_fail AND license_id IS NOT NULL
),
nxt AS (
    SELECT
        f.*,
        (
            SELECT MIN(n.inspection_date)
            FROM inspections n
            WHERE n.license_id = f.license_id
              AND n.inspection_date > f.inspection_date
        ) AS next_date
    FROM fails f
),
labeled AS (
    SELECT
        n.*,
        DATE_DIFF('day', n.inspection_date, n.next_date) AS gap_days,
        (
            SELECT COUNT(DISTINCT i.results)
            FROM inspections i
            WHERE i.license_id = n.license_id AND i.inspection_date = n.next_date
        ) AS next_result_count,
        (
            SELECT MIN(i.results)
            FROM inspections i
            WHERE i.license_id = n.license_id AND i.inspection_date = n.next_date
        ) AS next_result,
        (
            SELECT COUNT(*)
            FROM inspections i
            WHERE i.license_id = n.license_id
              AND i.inspection_date = n.next_date
              AND i.is_reinspection
        ) AS next_reinspection_rows
    FROM nxt n
)
SELECT
    inspection_id,
    license_id,
    dba_name,
    inspection_date AS fail_date,
    inspection_type AS fail_inspection_type,
    risk,
    facility_type,
    next_date,
    gap_days,
    CASE
        WHEN next_date IS NULL THEN 'No later inspection in extract'
        WHEN next_result_count > 1 THEN 'Ambiguous next-day results'
        ELSE next_result
    END AS followup_outcome,
    CASE WHEN next_date IS NOT NULL AND next_reinspection_rows > 0 THEN TRUE ELSE FALSE END AS next_is_reinspection,
    CASE
        WHEN next_date IS NULL THEN 'No later inspection'
        WHEN gap_days <= 14 THEN '0-14 days'
        WHEN gap_days <= 30 THEN '15-30 days'
        WHEN gap_days <= 90 THEN '31-90 days'
        ELSE 'Over 90 days'
    END AS gap_band
FROM labeled;

CREATE OR REPLACE TABLE kpi_followup AS
SELECT
    COUNT(*) AS fails_with_usable_license,
    COUNT(*) FILTER (WHERE next_date IS NULL) AS no_later_inspection,
    COUNT(*) FILTER (WHERE next_date IS NOT NULL) AS has_later_inspection,
    COUNT(*) FILTER (WHERE followup_outcome NOT IN ('No later inspection in extract', 'Ambiguous next-day results')) AS clear_followup,
    COUNT(*) FILTER (WHERE followup_outcome = 'Ambiguous next-day results') AS ambiguous_followup,
    COUNT(*) FILTER (WHERE followup_outcome = 'Pass') AS followup_pass,
    COUNT(*) FILTER (WHERE followup_outcome = 'Pass w/ Conditions') AS followup_pass_w_conditions,
    COUNT(*) FILTER (WHERE followup_outcome = 'Fail') AS followup_fail,
    COUNT(*) FILTER (
        WHERE followup_outcome NOT IN (
            'No later inspection in extract', 'Ambiguous next-day results',
            'Pass', 'Pass w/ Conditions', 'Fail'
        )
    ) AS followup_not_evaluated,
    COUNT(*) FILTER (WHERE next_is_reinspection) AS next_is_reinspection,
    ROUND(MEDIAN(gap_days), 1) AS median_gap_days,
    ROUND(AVG(gap_days), 1) AS avg_gap_days,
    ROUND(QUANTILE_CONT(gap_days, 0.9), 1) AS p90_gap_days,
    COUNT(*) FILTER (WHERE gap_days <= 14) AS within_14_days,
    COUNT(*) FILTER (WHERE gap_days <= 30) AS within_30_days,
    COUNT(*) FILTER (WHERE gap_days > 30) AS over_30_days,
    COUNT(*) FILTER (WHERE gap_days > 90) AS over_90_days,
    ROUND(100.0 * COUNT(*) FILTER (WHERE gap_days <= 14) / NULLIF(COUNT(*) FILTER (WHERE next_date IS NOT NULL), 0), 2) AS within_14_of_followed_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE next_is_reinspection) / NULLIF(COUNT(*) FILTER (WHERE next_date IS NOT NULL), 0), 2) AS next_reinspection_of_followed_pct,
    COUNT(*) FILTER (WHERE followup_outcome IN ('Pass', 'Pass w/ Conditions', 'Fail')) AS clear_evaluated_followup,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE followup_outcome = 'Fail')
        / NULLIF(COUNT(*) FILTER (WHERE followup_outcome IN ('Pass', 'Pass w/ Conditions', 'Fail')), 0)
    , 2) AS followup_fail_rate_pct,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE followup_outcome IN ('Pass', 'Pass w/ Conditions'))
        / NULLIF(COUNT(*) FILTER (WHERE followup_outcome IN ('Pass', 'Pass w/ Conditions', 'Fail')), 0)
    , 2) AS followup_pass_or_conditional_pct
FROM fail_followup;

CREATE OR REPLACE TABLE kpi_followup_by_risk AS
SELECT
    risk,
    COUNT(*) AS fails,
    COUNT(*) FILTER (WHERE followup_outcome IN ('Pass', 'Pass w/ Conditions', 'Fail')) AS clear_evaluated_followup,
    ROUND(MEDIAN(gap_days), 1) AS median_gap_days,
    COUNT(*) FILTER (WHERE followup_outcome = 'Fail') AS followup_fail,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE followup_outcome = 'Fail')
        / NULLIF(COUNT(*) FILTER (WHERE followup_outcome IN ('Pass', 'Pass w/ Conditions', 'Fail')), 0)
    , 2) AS followup_fail_rate_pct,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE gap_days <= 14)
        / NULLIF(COUNT(*) FILTER (WHERE next_date IS NOT NULL), 0)
    , 2) AS within_14_of_followed_pct
FROM fail_followup
GROUP BY 1
ORDER BY fails DESC, risk;

CREATE OR REPLACE TABLE kpi_gap_bands AS
SELECT
    gap_band,
    COUNT(*) AS fails,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM fail_followup
GROUP BY 1
ORDER BY CASE gap_band
    WHEN '0-14 days' THEN 1
    WHEN '15-30 days' THEN 2
    WHEN '31-90 days' THEN 3
    WHEN 'Over 90 days' THEN 4
    ELSE 5
END;

CREATE OR REPLACE TABLE kpi_repeat_fail AS
WITH per_license AS (
    SELECT license_id, COUNT(*) AS fails
    FROM inspections
    WHERE is_fail AND license_id IS NOT NULL
    GROUP BY 1
)
SELECT
    COUNT(*) AS licenses_with_fail,
    COUNT(*) FILTER (WHERE fails >= 2) AS licenses_with_2plus_fails,
    COUNT(*) FILTER (WHERE fails >= 3) AS licenses_with_3plus_fails,
    SUM(fails) AS fail_inspections_with_usable_license,
    SUM(fails) FILTER (WHERE fails >= 2) AS fails_on_repeat_licenses,
    ROUND(100.0 * SUM(fails) FILTER (WHERE fails >= 2) / SUM(fails), 2) AS repeat_license_share_of_fails_pct,
    MAX(fails) AS max_fails_on_one_license
FROM per_license;

CREATE OR REPLACE TABLE review_queue AS
WITH per_license AS (
    SELECT
        license_id,
        COUNT(*) FILTER (WHERE is_fail) AS fails,
        COUNT(*) AS inspections,
        MAX(inspection_date) FILTER (WHERE is_fail) AS last_fail_date,
        ARG_MAX(dba_name, inspection_date) AS latest_name,
        ARG_MAX(risk, inspection_date) AS latest_risk,
        ARG_MAX(facility_type, inspection_date) AS latest_facility_type
    FROM inspections
    WHERE license_id IS NOT NULL
    GROUP BY 1
),
latest_fail AS (
    SELECT license_id, followup_outcome, gap_days, next_date
    FROM (
        SELECT
            license_id,
            followup_outcome,
            gap_days,
            next_date,
            ROW_NUMBER() OVER (PARTITION BY license_id ORDER BY fail_date DESC, inspection_id DESC) AS rn
        FROM fail_followup
    )
    WHERE rn = 1
)
SELECT
    p.license_id,
    p.latest_name,
    p.latest_risk,
    p.latest_facility_type,
    p.inspections,
    p.fails,
    p.last_fail_date,
    f.followup_outcome AS latest_fail_followup,
    f.gap_days AS latest_fail_gap_days,
    CASE
        WHEN p.fails >= 3 THEN 'High'
        WHEN p.fails = 2 THEN 'Medium'
        WHEN f.followup_outcome = 'No later inspection in extract' THEN 'Medium'
        ELSE 'Lower'
    END AS review_priority
FROM per_license p
LEFT JOIN latest_fail f USING (license_id)
WHERE p.fails >= 2
   OR f.followup_outcome IN ('Fail', 'No later inspection in extract')
ORDER BY
    CASE
        WHEN p.fails >= 3 THEN 1
        WHEN p.fails = 2 THEN 2
        WHEN f.followup_outcome = 'No later inspection in extract' THEN 2
        ELSE 3
    END,
    p.fails DESC,
    p.license_id;
