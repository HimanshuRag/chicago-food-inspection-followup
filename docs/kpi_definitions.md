# KPI definitions

| KPI | Definition | Numerator | Denominator | Notes |
|---|---|---|---|---|
| Inspections | Inspection records in scope | Rows with inspection_date from 2023-01-01 to 2025-12-31 | — | 56,694 |
| Evaluated inspections | Records with a pass/fail outcome | Result is Pass, Pass w/ Conditions or Fail | — | 47,468 |
| Fail rate | Share of evaluated inspections that failed | Result = Fail | Evaluated inspections | 22.56% overall |
| Fail share of all records | Fails divided by every record, including visits with no pass/fail outcome | Result = Fail | All inspections | 18.89%. Not the headline fail rate |
| Follow-up | Next later inspection date for the same usable license after a Fail | — | — | Same-day rows are not follow-up |
| Median days to next inspection | Median of next inspection date minus fail date | — | Fails with a later inspection | 7.0 days |
| Within 14 days | Next inspection is 14 days or fewer after the fail | Gap <= 14 | Fails with a later inspection | 89.21%. Illustrative band |
| Follow-up fail rate | Share of clear evaluated follow-ups that failed | Next result = Fail | Next result is Pass, Pass w/ Conditions or Fail, and the next date has one distinct result | 12.40% |
| Repeat-fail license | Usable license with two or more Fail results in the period | — | — | 2,379 licenses |
| Repeat-license share of fails | Fails on repeat-fail licenses divided by fails with a usable license | Fails on licenses with 2+ fails | Fails with a usable license | 56.66% |
| Review queue | Licenses for a follow-up review list | 2+ fails, or latest fail has no later inspection | — | Priority rules are illustrative |

## Population rules

- License values that are blank or `0` are not usable for follow-up or repeat-fail counts.
- If the next date has more than one distinct result, the follow-up outcome is Ambiguous and is left out of the follow-up fail rate.
- A next result of Out of Business, No Entry or Not Ready is a clear follow-up, but it is not an evaluated follow-up.
- Risk values missing or equal to `All` are kept in the data and left out of risk comparisons.
