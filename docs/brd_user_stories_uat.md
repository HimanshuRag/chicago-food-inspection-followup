# BRD, user stories and UAT

## Business requirement document

**Problem.** Failed food inspections need a visible follow-up. Operations cannot tell from a single fail rate whether the next visit happened, whether it failed again, or whether the same license keeps failing.

**Objective.** Give inspection managers a monthly view of fail rates, follow-up timing, repeat fails, and a short review queue.

**In scope.** Chicago food inspections from 2023 through 2025. Outcome rates, follow-up after a fail, repeat-fail licenses, and an illustrative review queue.

**Out of scope.** Violation text, inspector workload, enforcement actions, and any official re-inspection SLA. The public extract does not include a scheduled re-inspection date.

**Stakeholders (assumed scenario).** Inspection operations manager, field supervisors, data/reporting analyst, and the business analyst who maintains the KPI definitions.

### Requirements

| ID | Requirement | Priority |
|---|---|---|
| BR-01 | Report the fail rate on evaluated inspections, and show visits with no pass/fail outcome separately. | Must |
| BR-02 | Show fail rate by inspection type, year, risk and facility type. | Must |
| BR-03 | For each fail with a usable license, identify the next later inspection and the days until it. | Must |
| BR-04 | Report the outcome of that next inspection, and flag ambiguous same-day conflicts. | Must |
| BR-05 | Identify licenses with two or more fails and their share of fails. | Must |
| BR-06 | Produce a review queue with illustrative priority rules. | Should |
| BR-07 | Refresh from a reproducible download that checks the source row count. | Must |

## User stories

**US-01.** As an inspection operations manager, I want the fail rate calculated only on evaluated inspections, so that Out of Business and No Entry visits do not dilute the rate.

**US-02.** As a field supervisor, I want complaint inspections compared with canvass inspections, so that complaint-driven work is visible separately from routine inspections.

**US-03.** As an inspection operations manager, I want to see how many days pass before the next inspection after a fail, so that slow follow-up can be reviewed.

**US-04.** As a reporting analyst, I want repeat-fail licenses listed with a priority, so that review starts with licenses that failed three or more times.

## UAT cases

| ID | Scenario | Expected result |
|---|---|---|
| UAT-01 | Load the extract | 56,694 rows and 56,694 distinct inspection_id values |
| UAT-02 | Calculate evaluated fail rate | 10,707 fails / 47,468 evaluated = 22.56% |
| UAT-03 | Compare complaint and canvass | Complaint 36.89%; Canvass 24.32% |
| UAT-04 | Follow-up timing | Median 7.0 days; 9,397 next inspections within 14 days |
| UAT-05 | Follow-up outcome | 1,272 of 10,259 clear evaluated follow-ups failed again (12.40%) |
| UAT-06 | Repeat fails | 2,379 licenses with 2+ fails account for 6,039 fails (56.66%) |
| UAT-07 | Review queue | 2,462 licenses; 830 High priority |
| UAT-08 | License exclusions | Blank license and license 0 are excluded from follow-up |
