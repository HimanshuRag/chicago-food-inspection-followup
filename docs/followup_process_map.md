# Follow-up process map

The map below is a BA view of the inspection follow-up recorded in the open data. It is not an official City of Chicago procedure diagram.

```mermaid
flowchart TD
    A[Inspection recorded] --> B{Result}
    B -->|Pass or Pass w/ Conditions| C[No fail follow-up in this analysis]
    B -->|Out of Business, No Entry, Not Ready, Business Not Located| D[Not an evaluated outcome]
    B -->|Fail| E{Usable license?}
    E -->|No| F[Exclude from license follow-up]
    E -->|Yes| G[Find next later inspection date for the same license]
    G -->|None in extract| H[Review: no later inspection]
    G -->|Next date has conflicting results| I[Ambiguous follow-up]
    G -->|Clear next result| J{Next result}
    J -->|Pass or Pass w/ Conditions| K[Follow-up cleared]
    J -->|Fail| L[Failed again: count toward repeat-fail review]
    J -->|Not evaluated| M[Next visit did not produce a pass/fail result]
    L --> N[Review queue: High if license failed 3 or more times]
```

## As-is observations from the data

- Most fails with a later inspection are followed within 14 days (median 7.0 days).
- The next visit is usually recorded as a re-inspection (97.28% of followed fails).
- A later fail is itself a new fail, so the latest fail on a license is rarely followed by another fail inside this extract. Repeat problems show up as licenses with several fails, not as the latest fail failing again.

## To-be reporting process

1. Download the inspection extract and confirm the source count.
2. Classify evaluated outcomes and exclude unusable licenses from follow-up.
3. Link each fail to the next later inspection.
4. Publish fail rate, follow-up timing, follow-up outcome and repeat-fail counts.
5. Send the illustrative review queue to supervisors for manual review.
