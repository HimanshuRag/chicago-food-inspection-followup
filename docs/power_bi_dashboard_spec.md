# Power BI dashboard specification

## Star schema

| Table | Grain | Key | Role |
|---|---|---|---|
| bi_fact_inspection | One inspection | inspection_id | Fact |
| bi_dim_license | One usable license | license_id | Dimension |
| bi_dim_date | One inspection date | inspection_date | Dimension |

Relationships:

- bi_fact_inspection[license_id] many-to-one bi_dim_license[license_id]
- bi_fact_inspection[inspection_date] many-to-one bi_dim_date[inspection_date]

Files are in `outputs/bi/`.

## Measures

```DAX
Inspections = COUNTROWS ( bi_fact_inspection )

Evaluated Inspections =
CALCULATE (
    [Inspections],
    bi_fact_inspection[is_evaluated] = TRUE ()
)

Failed Inspections =
CALCULATE (
    [Inspections],
    bi_fact_inspection[is_fail] = TRUE ()
)

Fail Rate =
DIVIDE ( [Failed Inspections], [Evaluated Inspections] )
```

Follow-up measures should use `outputs/tables/kpi_followup.csv` or a follow-up fact built from `fail_followup`, because the next inspection is a license-level sequence, not a column on the inspection fact.

## Pages

1. **Overview.** Inspections, evaluated inspections, fail rate, fail rate by year, monthly trend.
2. **Inspection type and facility.** Fail rate by inspection type, risk and facility type.
3. **Follow-up.** Median days to next inspection, timing bands, next outcome.
4. **Repeat fails.** Licenses with 2+ fails, share of fails, review queue by priority.

## Slicers

Year, inspection type, risk, facility type.

## Notes

- Do not average monthly fail rates to get the annual fail rate. Divide total fails by total evaluated inspections.
- Label the 14-day band as an illustrative review band.
