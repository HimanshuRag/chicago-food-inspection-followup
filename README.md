# Chicago Food Inspection Follow-up

Business analyst case study on Chicago food inspections from 2023 to 2025: how often inspections fail, which inspection types fail most, how quickly a failed inspection is followed by another visit, what that next visit finds, and which licenses fail repeatedly. It includes KPI definitions, a BRD with user stories and UAT cases, a follow-up process map, and a Power BI star-schema specification.

**Author:** Himanshu Raghav ([GitHub: HimanshuRag](https://github.com/HimanshuRag)) · Business Analyst & Operations

## Data source and scope

- **Dataset:** City of Chicago, *Food Inspections* (dataset id `4ijn-s7e5`), [Chicago Data Portal](https://data.cityofchicago.org/Health-Human-Services/Food-Inspections/4ijn-s7e5).
- **Scope:** inspections dated **1 January 2023 through 31 December 2025**.
- **Row-count check:** the source reports **56,694** inspections for this filter. The extract has **56,694** rows and 56,694 distinct `inspection_id` values.
- **Columns used:** `inspection_id`, `dba_name`, `aka_name`, `license_`, `facility_type`, `risk`, `address`, `zip`, `inspection_date`, `inspection_type`, `results`, `latitude`, `longitude`. The violations text is not downloaded because this analysis does not use it.
- **Extract file:** `data/raw/chicago_food_inspections_2023_2025.csv.gz` is not stored in the repository. Run `python scripts/download_data.py` to fetch it. The script checks the row count and distinct `inspection_id` count against the source before replacing the file.
- **Real data, nothing synthetic.** Every figure below is calculated from the published records. Review thresholds and the review-queue priority rules are illustrative and labelled as such.
- **Snapshot:** the extract was downloaded on 29 December 2026. Later corrections to the source would change the figures.

## Business problem

A failed food inspection is only useful to operations if the next visit happens and the result is visible. Managers need to know where fails concentrate, whether follow-up visits happen promptly, how often the next visit fails again, and which licenses fail more than once, so review effort goes to repeat problems rather than to every fail equally.

## Definitions

- **Evaluated inspection:** result is Pass, Pass w/ Conditions, or Fail.
- **Fail rate:** Fail divided by evaluated inspections. Visits recorded as Out of Business, No Entry, Not Ready or Business Not Located are not treated as pass/fail outcomes.
- **Usable license:** `license_` is present and not `0`.
- **Follow-up:** for a Fail with a usable license, the next later inspection date for the same license. Same-day rows are not treated as follow-up.
- **Ambiguous follow-up:** the next date has more than one distinct result.
- **Illustrative timing bands:** within 14 days, 15-30 days, 31-90 days, and over 90 days. These are review bands for this case study, not a published City SLA.
- Full definitions: [docs/kpi_definitions.md](docs/kpi_definitions.md).

## Executive summary

- **56,694** inspections are in scope. **47,468** are evaluated. **10,707** failed, which is **22.56%** of evaluated inspections and **18.89%** of all records.
- **The fail rate eased over the three years.** Evaluated fail rate: **24.88%** in 2023, **21.76%** in 2024 and **21.11%** in 2025.
- **Complaint inspections fail more often than routine canvass inspections.** Complaint fail rate **36.89%**, against **24.32%** for Canvass. Canvass re-inspections fail at **11.57%**.
- **Risk category does not separate fail rates much.** Risk 1 (High) **22.56%**, Risk 2 (Medium) **21.93%**, Risk 3 (Low) **24.54%**.
- **Follow-up is usually quick.** Of **10,659** fails with a usable license, **10,533** have a later inspection. Median days to that next inspection: **7.0**. **9,397** next inspections (**89.21%** of those with a later inspection) were within 14 days. **10,246** of the later visits (**97.28%**) included a re-inspection.
- **Most clear follow-ups do not fail again.** Of **10,259** clear follow-ups with an evaluated result, **1,272** failed again (**12.40%**), and **8,987** passed or passed with conditions (**87.60%**).
- **Repeat fails are concentrated.** **2,379** licenses failed two or more times. They account for **6,039** of **10,659** fails with a usable license (**56.66%**). **830** licenses failed three or more times.
- **Illustrative review queue:** **2,462** licenses, of which **830** are High priority because they failed three or more times.

## Key verified metrics

| Metric | Value |
|---|---:|
| Inspections in scope | 56,694 |
| Source count for scope | 56,694 |
| Evaluated inspections | 47,468 |
| Failed inspections | 10,707 |
| Fail rate of evaluated inspections | 22.56% |
| Fail share of all records | 18.89% |
| Not evaluated | 9,226 |
| 2023 evaluated fail rate | 24.88% |
| 2024 evaluated fail rate | 21.76% |
| 2025 evaluated fail rate | 21.11% |
| Complaint evaluated fail rate | 36.89% |
| Canvass evaluated fail rate | 24.32% |
| Canvass re-inspection evaluated fail rate | 11.57% |
| Fails with a usable license | 10,659 |
| Fails with a later inspection | 10,533 |
| No later inspection in extract | 126 |
| Median days to next inspection | 7.0 |
| Next inspection within 14 days | 9,397 |
| Within 14 days, share of followed fails | 89.21% |
| Next visit includes a re-inspection | 10,246 |
| Next visit includes a re-inspection, share of followed fails | 97.28% |
| Clear evaluated follow-ups | 10,259 |
| Follow-up failed again | 1,272 |
| Follow-up failed again (%) | 12.40% |
| Follow-up passed or passed with conditions (%) | 87.60% |
| Licenses with at least one fail | 6,999 |
| Licenses with 2 or more fails | 2,379 |
| Licenses with 3 or more fails | 830 |
| Fails on licenses with 2 or more fails | 6,039 |
| Share of usable-license fails on repeat-fail licenses | 56.66% |
| Review queue licenses | 2,462 |
| Review queue High priority | 830 |

All values are produced by `scripts/run_pipeline.py` and stored in `outputs/tables/`. `tests/test_verification.py` checks every figure in this README against those outputs.

## Data-quality audit

| Check | Result | Treatment |
|---|---:|---|
| Rows loaded | 56,694 | One row per inspection record |
| Duplicate inspection_id | 0 | None found |
| Missing inspection date | 0 | None found |
| Outside 2023-2025 | 0 | None found; scope filter holds |
| Missing license | 2 | Excluded from license-level follow-up and repeat-fail counts |
| License = 0 | 162 | Treated as no usable license; excluded from license-level follow-up |
| Missing facility type | 249 | Kept as Unspecified |
| Risk missing or "All" | 42 | Kept; excluded from risk comparisons |
| Missing zip | 6 | Kept; zip is not used in KPIs |
| Same license and same day, more than one row | 386 | Follow-up uses the next later date, not a same-day row |
| Same license and same day, conflicting results | 342 | If that date is a follow-up date, the outcome is treated as ambiguous |

## Results by year

| Year | Inspections | Evaluated | Fails | Fail rate of evaluated |
|---|---:|---:|---:|---:|
| 2023 | 18,261 | 15,413 | 3,835 | 24.88% |
| 2024 | 19,228 | 15,995 | 3,481 | 21.76% |
| 2025 | 19,205 | 16,060 | 3,391 | 21.11% |

![Monthly inspections and fail rate](outputs/charts/01_monthly_inspections_and_fail_rate.svg)

## Fail rate by inspection type

Types with at least 100 evaluated inspections.

| Inspection type | Inspections | Evaluated | Fails | Fail rate of evaluated |
|---|---:|---:|---:|---:|
| Complaint | 5,305 | 4,898 | 1,807 | 36.89% |
| License | 7,467 | 6,164 | 1,568 | 25.44% |
| Canvass | 28,337 | 24,236 | 5,895 | 24.32% |
| Complaint Re-Inspection | 2,241 | 2,212 | 306 | 13.83% |
| Short Form Complaint | 1,080 | 1,062 | 142 | 13.37% |
| Canvass Re-Inspection | 7,095 | 7,037 | 814 | 11.57% |
| License Re-Inspection | 1,695 | 1,682 | 137 | 8.15% |

![Fail rate by inspection type](outputs/charts/02_fail_rate_by_inspection_type.svg)

## Time to the next inspection after a fail

| Band | Failed inspections | Share |
|---|---:|---:|
| 0-14 days | 9,397 | 88.16% |
| 15-30 days | 652 | 6.12% |
| 31-90 days | 328 | 3.08% |
| Over 90 days | 156 | 1.46% |
| No later inspection | 126 | 1.18% |

The 14-day, 30-day and 90-day cuts are illustrative review bands. Of the 126 fails with no later inspection, 101 are in 2025, so some are censored by the end of the extract.

![Days to next inspection](outputs/charts/03_days_to_next_inspection.svg)

## Outcome of the next inspection

| Next outcome | Failed inspections | Share of fails with a usable license |
|---|---:|---:|
| Pass | 8,246 | 77.36% |
| Pass w/ Conditions | 741 | 6.95% |
| Fail | 1,272 | 11.93% |
| Not evaluated | 176 | 1.65% |
| Ambiguous next-day results | 98 | 0.92% |
| No later inspection | 126 | 1.18% |

![Follow-up outcome](outputs/charts/04_followup_outcome.svg)

## Repeat failures

| Measure | Value |
|---|---:|
| Licenses with at least one fail | 6,999 |
| Licenses with exactly one fail | 4,620 |
| Licenses with 2 or more fails | 2,379 |
| Fails on licenses with exactly one fail | 4,620 |
| Fails on licenses with 2 or more fails | 6,039 |
| Maximum fails on one license | 10 |

![Repeat fail licenses](outputs/charts/05_repeat_fail_licenses.svg)

## Facility types

Facility types with at least 300 evaluated inspections.

| Facility type | Inspections | Evaluated | Fails | Fail rate of evaluated |
|---|---:|---:|---:|---:|
| School | 3,446 | 3,360 | 881 | 26.22% |
| Long Term Care | 579 | 540 | 139 | 25.74% |
| Grocery Store | 5,384 | 4,434 | 1,090 | 24.58% |
| Restaurant | 40,172 | 33,077 | 7,384 | 22.32% |
| Children's Services Facility | 2,072 | 1,896 | 328 | 17.30% |

Restaurants are **70.86%** of inspections. Risk 1 (High) is **80.79%** of inspections.

## Illustrative review queue

`outputs/tables/review_queue.csv` lists licenses that failed at least twice, plus licenses whose latest fail has no later inspection in the extract.

| Priority | Rule | Licenses |
|---|---|---:|
| High | 3 or more fails in 2023-2025 | 830 |
| Medium | 2 fails, or 1 fail with no later inspection | 1,632 |

These rules are illustrative. They are a starting list for review, not an enforcement decision.

## Repository layout

```
scripts/download_data.py     Download the 2023-2025 extract and check the source count
scripts/run_pipeline.py      Run SQL, write tables, star schema and SVG charts
sql/01_staging_dq.sql        Staging and data-quality checks
sql/02_outcomes.sql          Fail-rate KPIs
sql/03_followup.sql          Follow-up, repeat fails and review queue
docs/                        KPI definitions, BRD, user stories, UAT, process map, Power BI spec
outputs/tables/              KPI outputs
outputs/charts/              SVG charts
outputs/bi/                  Star-schema tables for Power BI
tests/test_verification.py   Checks README figures against pipeline outputs
```

## How to reproduce

```bash
python -m pip install -r requirements.txt
python scripts/download_data.py
python scripts/run_pipeline.py
python -m pytest tests -v
```

## Limitations

- The next later inspection is a proxy for follow-up. It is usually a re-inspection, but not always.
- A license number can appear with more than one business name over time (**226** usable licenses). Follow-up is by license number, not by name.
- Fails near the end of 2025 may not yet have a later inspection in the extract.
- The public file does not include inspector assignment or a scheduled re-inspection date, so lateness against an official due date cannot be measured.
