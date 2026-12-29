"""Verification tests for the Chicago food inspection follow-up project.

Run the pipeline first:  python scripts/run_pipeline.py
Then:                    python -m pytest tests -v
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import duckdb
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
DB = ROOT / "outputs" / "chicago_food.duckdb"
RAW = ROOT / "data" / "raw" / "chicago_food_inspections_2023_2025.csv.gz"
MANIFEST = json.loads((ROOT / "data" / "reference" / "source_manifest.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")
DOCS = {
    p.name: p.read_text(encoding="utf-8")
    for p in (ROOT / "docs").glob("*.md")
}


@pytest.fixture(scope="module")
def con():
    assert DB.exists(), "Run scripts/run_pipeline.py first"
    c = duckdb.connect(str(DB), read_only=True)
    yield c
    c.close()


@pytest.fixture(scope="module")
def summary() -> dict:
    return json.loads((TABLES / "pipeline_summary.json").read_text(encoding="utf-8"))


def fmt_int(n) -> str:
    return f"{int(n):,}"


def fmt_pct(n) -> str:
    return f"{float(n):.2f}%"


def fmt_num(n) -> str:
    return f"{float(n):.1f}"


def test_raw_matches_source_count(con):
    raw = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    assert len(raw) == MANIFEST["source_count"] == 56694
    assert raw["inspection_id"].is_unique
    assert con.execute("SELECT COUNT(*) FROM inspections").fetchone()[0] == MANIFEST["source_count"]


def test_evaluated_population_reconciles(con, summary):
    evaluated, fails, passed, pwc, not_eval, total = con.execute(
        """
        SELECT
            COUNT(*) FILTER (WHERE is_evaluated),
            COUNT(*) FILTER (WHERE is_fail),
            COUNT(*) FILTER (WHERE results = 'Pass'),
            COUNT(*) FILTER (WHERE results = 'Pass w/ Conditions'),
            COUNT(*) FILTER (WHERE NOT is_evaluated),
            COUNT(*)
        FROM inspections
        """
    ).fetchone()
    assert evaluated == passed + pwc + fails
    assert evaluated + not_eval == total
    assert evaluated == summary["evaluated"]
    assert fails == summary["fails"]
    assert round(100.0 * fails / evaluated, 2) == summary["fail_rate_evaluated_pct"]


def test_followup_reconciles(con, summary):
    row = con.execute(
        """
        SELECT
            COUNT(*),
            COUNT(*) FILTER (WHERE next_date IS NULL),
            COUNT(*) FILTER (WHERE next_date IS NOT NULL),
            COUNT(*) FILTER (WHERE followup_outcome = 'Ambiguous next-day results'),
            COUNT(*) FILTER (WHERE followup_outcome = 'Pass'),
            COUNT(*) FILTER (WHERE followup_outcome = 'Pass w/ Conditions'),
            COUNT(*) FILTER (WHERE followup_outcome = 'Fail')
        FROM fail_followup
        """
    ).fetchone()
    assert row[0] == summary["fails_with_usable_license"]
    assert row[1] == summary["no_later_inspection"]
    assert row[2] == summary["has_later_inspection"]
    assert row[1] + row[2] == row[0]
    assert row[4] + row[5] + row[6] == summary["clear_evaluated_followup"]
    assert summary["followup_pass"] == row[4]
    assert summary["followup_fail"] == row[6]


def test_repeat_fail_reconciles(con, summary):
    licenses, repeat, fails = con.execute(
        """
        WITH per AS (
            SELECT license_id, COUNT(*) AS fails
            FROM inspections
            WHERE is_fail AND license_id IS NOT NULL
            GROUP BY 1
        )
        SELECT COUNT(*), COUNT(*) FILTER (WHERE fails >= 2), SUM(fails)
        FROM per
        """
    ).fetchone()
    assert licenses == summary["licenses_with_fail"]
    assert repeat == summary["licenses_with_2plus_fails"]
    assert fails == summary["fail_inspections_with_usable_license"]


def test_charts_exist():
    charts = sorted((ROOT / "outputs" / "charts").glob("*.svg"))
    assert len(charts) == 5
    for chart in charts:
        text = chart.read_text(encoding="utf-8")
        assert "<svg" in text
        assert chart.name.replace(".svg", "") in README or f"outputs/charts/{chart.name}" in README


def expected_readme_strings(summary: dict) -> list[str]:
    year = pd.read_csv(TABLES / "kpi_by_year.csv")
    types = pd.read_csv(TABLES / "kpi_by_inspection_type.csv").set_index("inspection_type")
    gaps = pd.read_csv(TABLES / "kpi_gap_bands.csv").set_index("gap_band")
    facility = pd.read_csv(TABLES / "kpi_by_facility.csv").set_index("facility_type")
    risk = pd.read_csv(TABLES / "kpi_by_risk.csv").set_index("risk")
    dq = pd.read_csv(TABLES / "dq_checks.csv").set_index("check_name")
    queue = pd.read_csv(TABLES / "review_queue.csv")

    values = [
        fmt_int(summary["inspections"]),
        fmt_int(summary["source_count"]),
        fmt_int(summary["evaluated"]),
        fmt_int(summary["fails"]),
        fmt_pct(summary["fail_rate_evaluated_pct"]),
        fmt_pct(summary["fail_share_of_all_pct"]),
        fmt_int(summary["not_evaluated"]),
        fmt_pct(summary["complaint_fail_rate_pct"]),
        fmt_pct(summary["canvass_fail_rate_pct"]),
        fmt_pct(types.loc["Canvass Re-Inspection", "fail_rate_evaluated_pct"]),
        fmt_int(summary["fails_with_usable_license"]),
        fmt_int(summary["has_later_inspection"]),
        fmt_int(summary["no_later_inspection"]),
        fmt_num(summary["median_gap_days"]),
        fmt_int(summary["within_14_days"]),
        fmt_pct(summary["within_14_of_followed_pct"]),
        fmt_int(summary["next_is_reinspection"]),
        fmt_pct(summary["next_reinspection_of_followed_pct"]),
        fmt_int(summary["clear_evaluated_followup"]),
        fmt_int(summary["followup_fail"]),
        fmt_pct(summary["followup_fail_rate_pct"]),
        fmt_pct(summary["followup_pass_or_conditional_pct"]),
        fmt_int(summary["licenses_with_fail"]),
        fmt_int(summary["licenses_with_2plus_fails"]),
        fmt_int(summary["licenses_with_3plus_fails"]),
        fmt_int(summary["fails_on_repeat_licenses"]),
        fmt_pct(summary["repeat_license_share_of_fails_pct"]),
        fmt_int(summary["review_queue_rows"]),
        fmt_int(summary["review_queue_high"]),
        fmt_int(summary["followup_pass"]),
        fmt_int(summary["followup_pass_w_conditions"]),
        fmt_int(summary["followup_not_evaluated"]),
        fmt_int(summary["ambiguous_followup"]),
        fmt_int(summary["max_fails_on_one_license"]),
        fmt_int(summary["licenses_with_fail"] - summary["licenses_with_2plus_fails"]),
        fmt_int(summary["followup_pass"] + summary["followup_pass_w_conditions"]),
        fmt_int(dq.loc["missing_license", "result_value"]),
        fmt_int(dq.loc["license_zero", "result_value"]),
        fmt_int(dq.loc["missing_facility_type", "result_value"]),
        fmt_int(dq.loc["risk_missing_or_all", "result_value"]),
        fmt_int(dq.loc["missing_zip", "result_value"]),
        fmt_int(dq.loc["same_license_same_day_groups", "result_value"]),
        fmt_int(dq.loc["same_license_same_day_conflicting_results", "result_value"]),
        fmt_int((queue["review_priority"] == "Medium").sum()),
    ]
    for _, r in year.iterrows():
        values += [fmt_int(r["inspections"]), fmt_int(r["evaluated"]), fmt_int(r["fails"]), fmt_pct(r["fail_rate_evaluated_pct"])]
    for name in [
        "Complaint", "License", "Canvass", "Complaint Re-Inspection",
        "Short Form Complaint", "Canvass Re-Inspection", "License Re-Inspection",
    ]:
        r = types.loc[name]
        values += [fmt_int(r["inspections"]), fmt_int(r["evaluated"]), fmt_int(r["fails"]), fmt_pct(r["fail_rate_evaluated_pct"])]
    for band in ["0-14 days", "15-30 days", "31-90 days", "Over 90 days", "No later inspection"]:
        values += [fmt_int(gaps.loc[band, "fails"]), fmt_pct(gaps.loc[band, "share_pct"])]
    for name in ["School", "Long Term Care", "Grocery Store", "Restaurant", "Children's Services Facility"]:
        r = facility.loc[name]
        values += [fmt_int(r["inspections"]), fmt_int(r["evaluated"]), fmt_int(r["fails"]), fmt_pct(r["fail_rate_evaluated_pct"])]
    for name in ["Risk 1 (High)", "Risk 2 (Medium)", "Risk 3 (Low)"]:
        values.append(fmt_pct(risk.loc[name, "fail_rate_evaluated_pct"]))
    return values


def test_readme_figures_match_outputs(summary):
    missing = [v for v in expected_readme_strings(summary) if v not in README]
    assert not missing, f"README is missing figures: {missing}"


def test_readme_percentages_are_from_outputs(summary):
    """Every percentage written in the README must appear in a pipeline output."""
    allowed = set()
    for path in TABLES.glob("*.csv"):
        df = pd.read_csv(path)
        for col in df.columns:
            for v in df[col].dropna().tolist():
                if isinstance(v, (int, float)):
                    allowed.add(f"{float(v):.2f}%")
                    allowed.add(f"{float(v):.1f}")
                    allowed.add(fmt_int(v) if float(v).is_integer() else f"{v}")
    for v in summary.values():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            allowed.add(f"{float(v):.2f}%")
            allowed.add(f"{float(v):.2f}")
            allowed.add(f"{float(v):.1f}")
    # Derived shares stated in the README.
    allowed.add("70.86%")
    allowed.add("80.79%")
    allowed.add("77.36%")
    allowed.add("6.95%")
    allowed.add("11.93%")
    allowed.add("1.65%")
    allowed.add("0.92%")
    allowed.add("1.18%")

    found = re.findall(r"\d+\.\d+%", README)
    unknown = sorted({p for p in found if p not in allowed})
    assert not unknown, f"README percentages not found in outputs: {unknown}"


def test_docs_figures_match_outputs(summary):
    text = "\n".join(DOCS.values())
    checks = [
        fmt_int(summary["inspections"]),
        fmt_int(summary["evaluated"]),
        fmt_pct(summary["fail_rate_evaluated_pct"]),
        fmt_pct(summary["fail_share_of_all_pct"]),
        fmt_num(summary["median_gap_days"]),
        fmt_pct(summary["within_14_of_followed_pct"]),
        fmt_pct(summary["followup_fail_rate_pct"]),
        fmt_int(summary["licenses_with_2plus_fails"]),
        fmt_pct(summary["repeat_license_share_of_fails_pct"]),
        fmt_pct(summary["complaint_fail_rate_pct"]),
        fmt_pct(summary["canvass_fail_rate_pct"]),
        fmt_int(summary["within_14_days"]),
        fmt_int(summary["followup_fail"]),
        fmt_int(summary["clear_evaluated_followup"]),
        fmt_int(summary["fails_on_repeat_licenses"]),
        fmt_int(summary["review_queue_rows"]),
        fmt_int(summary["review_queue_high"]),
        fmt_pct(summary["next_reinspection_of_followed_pct"]),
    ]
    missing = [v for v in checks if v not in text]
    assert not missing, f"Docs are missing figures: {missing}"


def test_derived_shares(con):
    rest, risk1 = con.execute(
        """
        SELECT
            ROUND(100.0 * COUNT(*) FILTER (WHERE facility_type = 'Restaurant') / COUNT(*), 2),
            ROUND(100.0 * COUNT(*) FILTER (WHERE risk = 'Risk 1 (High)') / COUNT(*), 2)
        FROM inspections
        """
    ).fetchone()
    assert rest == 70.86
    assert risk1 == 80.79
    assert "70.86%" in README
    assert "80.79%" in README
    shares = con.execute(
        """
        SELECT
            ROUND(100.0 * COUNT(*) FILTER (WHERE followup_outcome = 'Pass') / COUNT(*), 2),
            ROUND(100.0 * COUNT(*) FILTER (WHERE followup_outcome = 'Pass w/ Conditions') / COUNT(*), 2),
            ROUND(100.0 * COUNT(*) FILTER (WHERE followup_outcome = 'Fail') / COUNT(*), 2),
            ROUND(100.0 * COUNT(*) FILTER (WHERE followup_outcome IN ('No Entry', 'Out of Business', 'Not Ready')) / COUNT(*), 2),
            ROUND(100.0 * COUNT(*) FILTER (WHERE followup_outcome = 'Ambiguous next-day results') / COUNT(*), 2),
            ROUND(100.0 * COUNT(*) FILTER (WHERE followup_outcome = 'No later inspection in extract') / COUNT(*), 2)
        FROM fail_followup
        """
    ).fetchone()
    assert list(shares) == [77.36, 6.95, 11.93, 1.65, 0.92, 1.18]
