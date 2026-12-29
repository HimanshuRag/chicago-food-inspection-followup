#!/usr/bin/env python3
"""Build the Chicago food inspection follow-up analysis.

Reads data/raw/chicago_food_inspections_2023_2025.csv.gz, runs the SQL files,
writes KPI tables, a Power BI star schema, charts and pipeline_summary.json.

Usage: python scripts/run_pipeline.py
"""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "chicago_food_inspections_2023_2025.csv.gz"
DB = ROOT / "outputs" / "chicago_food.duckdb"
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"
BI = ROOT / "outputs" / "bi"
SQL = ROOT / "sql"
MANIFEST = ROOT / "data" / "reference" / "source_manifest.json"

NAVY = "#1f4e79"
TEAL = "#2a9d8f"
RED = "#c0392b"
GOLD = "#d4a017"
GREY = "#7f8c8d"


def export(con: duckdb.DuckDBPyConnection, table: str) -> pd.DataFrame:
    df = con.execute(f"SELECT * FROM {table}").df()
    df.to_csv(TABLES / f"{table}.csv", index=False)
    return df


def style(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)


def chart_monthly(monthly: pd.DataFrame) -> None:
    fig, ax1 = plt.subplots(figsize=(10, 4.6))
    ax1.bar(monthly["month"], monthly["inspections"], color="#d6e2f0", label="Inspections")
    ax1.set_ylabel("Inspections")
    ax1.set_xticks(range(0, len(monthly), 3))
    ax1.set_xticklabels(monthly["month"].iloc[::3], rotation=45, ha="right")
    ax2 = ax1.twinx()
    ax2.plot(monthly["month"], monthly["fail_rate_evaluated_pct"], color=RED, marker="o", linewidth=1.8, label="Fail rate")
    ax2.set_ylabel("Fail rate of evaluated inspections (%)")
    ax2.set_ylim(0, 45)
    ax1.set_title("Chicago food inspections by month, 2023-2025")
    style(ax1)
    ax2.spines["top"].set_visible(False)
    fig.tight_layout()
    fig.savefig(CHARTS / "01_monthly_inspections_and_fail_rate.svg")
    plt.close(fig)


def chart_types(types: pd.DataFrame) -> None:
    keep = types[types["evaluated"] >= 100].sort_values("fail_rate_evaluated_pct")
    fig, ax = plt.subplots(figsize=(9, 5.2))
    colors = [RED if t == "Complaint" else NAVY for t in keep["inspection_type"]]
    ax.barh(keep["inspection_type"], keep["fail_rate_evaluated_pct"], color=colors)
    for y, v in enumerate(keep["fail_rate_evaluated_pct"]):
        ax.text(v + 0.4, y, f"{v:.2f}%", va="center", fontsize=8)
    ax.set_xlabel("Fail rate of evaluated inspections (%)")
    ax.set_title("Fail rate by inspection type (types with at least 100 evaluated inspections)")
    ax.set_xlim(0, max(keep["fail_rate_evaluated_pct"]) + 8)
    style(ax)
    ax.grid(axis="x", color="#e6e6e6", linewidth=0.8)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(CHARTS / "02_fail_rate_by_inspection_type.svg")
    plt.close(fig)


def chart_gaps(bands: pd.DataFrame) -> None:
    order = ["0-14 days", "15-30 days", "31-90 days", "Over 90 days", "No later inspection"]
    b = bands.set_index("gap_band").reindex(order).fillna(0).reset_index()
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.bar(b["gap_band"], b["fails"], color=[TEAL, NAVY, GOLD, RED, GREY])
    for x, (n, p) in enumerate(zip(b["fails"], b["share_pct"])):
        ax.text(x, n + 80, f"{int(n):,}\n{p:.2f}%", ha="center", fontsize=8)
    ax.set_ylabel("Failed inspections")
    ax.set_title("Days until the next inspection after a fail")
    ax.set_ylim(0, max(b["fails"]) * 1.18)
    style(ax)
    fig.tight_layout()
    fig.savefig(CHARTS / "03_days_to_next_inspection.svg")
    plt.close(fig)


def chart_followup(fu: pd.Series) -> None:
    labels = ["Pass", "Pass w/ Conditions", "Fail", "Not evaluated", "Ambiguous", "No later inspection"]
    values = [
        int(fu["followup_pass"]),
        int(fu["followup_pass_w_conditions"]),
        int(fu["followup_fail"]),
        int(fu["followup_not_evaluated"]),
        int(fu["ambiguous_followup"]),
        int(fu["no_later_inspection"]),
    ]
    colors = [TEAL, NAVY, RED, GOLD, GREY, "#b0b0b0"]
    fig, ax = plt.subplots(figsize=(8.4, 4.4))
    ax.bar(labels, values, color=colors)
    total = sum(values)
    for x, v in enumerate(values):
        ax.text(x, v + 80, f"{v:,}\n{100 * v / total:.2f}%", ha="center", fontsize=8)
    ax.set_ylabel("Failed inspections with a usable license")
    ax.set_title("Outcome of the next inspection after a fail")
    ax.set_ylim(0, max(values) * 1.18)
    style(ax)
    fig.tight_layout()
    fig.savefig(CHARTS / "04_followup_outcome.svg")
    plt.close(fig)


def chart_repeat(repeat: pd.Series) -> None:
    labels = ["Licenses with\n1 fail", "Licenses with\n2 or more fails"]
    licenses = [
        int(repeat["licenses_with_fail"] - repeat["licenses_with_2plus_fails"]),
        int(repeat["licenses_with_2plus_fails"]),
    ]
    fails = [
        int(repeat["fail_inspections_with_usable_license"] - repeat["fails_on_repeat_licenses"]),
        int(repeat["fails_on_repeat_licenses"]),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 4.2))
    axes[0].bar(labels, licenses, color=[NAVY, RED])
    axes[1].bar(labels, fails, color=[NAVY, RED])
    axes[0].set_title("Licenses with at least one fail")
    axes[1].set_title("Failed inspections on those licenses")
    for ax, vals in zip(axes, (licenses, fails)):
        for x, v in enumerate(vals):
            ax.text(x, v + max(vals) * 0.02, f"{v:,}", ha="center", fontsize=9)
        ax.set_ylim(0, max(vals) * 1.15)
        style(ax)
    fig.suptitle("Repeat failures, 2023-2025", fontsize=12)
    fig.tight_layout()
    fig.savefig(CHARTS / "05_repeat_fail_licenses.svg")
    plt.close(fig)


def main() -> None:
    if not RAW.exists():
        raise SystemExit(f"Missing {RAW}. Run python scripts/download_data.py first.")
    for p in (TABLES, CHARTS, BI, DB.parent):
        p.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()

    con = duckdb.connect(str(DB))
    con.execute(
        "CREATE TABLE raw_inspections AS SELECT * FROM read_csv(?, all_varchar=true, header=true)",
        [str(RAW)],
    )
    for name in ("01_staging_dq.sql", "02_outcomes.sql", "03_followup.sql"):
        con.execute((SQL / name).read_text(encoding="utf-8"))

    tables = [
        "dq_checks",
        "kpi_overall",
        "kpi_by_year",
        "kpi_by_month",
        "kpi_by_result",
        "kpi_by_inspection_type",
        "kpi_by_risk",
        "kpi_by_facility",
        "kpi_complaint_share",
        "kpi_followup",
        "kpi_followup_by_risk",
        "kpi_gap_bands",
        "kpi_repeat_fail",
        "review_queue",
    ]
    frames = {t: export(con, t) for t in tables}

    con.execute(
        """
        CREATE OR REPLACE TABLE bi_fact_inspection AS
        SELECT
            inspection_id,
            license_id,
            inspection_date,
            inspection_type,
            results,
            risk,
            facility_type,
            is_evaluated,
            is_fail,
            is_reinspection,
            is_complaint
        FROM inspections
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE bi_dim_license AS
        SELECT
            license_id,
            ARG_MAX(dba_name, inspection_date) AS latest_name,
            ARG_MAX(facility_type, inspection_date) AS latest_facility_type,
            ARG_MAX(risk, inspection_date) AS latest_risk,
            COUNT(*) AS inspections,
            COUNT(*) FILTER (WHERE is_fail) AS fails
        FROM inspections
        WHERE license_id IS NOT NULL
        GROUP BY 1
        """
    )
    con.execute(
        """
        CREATE OR REPLACE TABLE bi_dim_date AS
        SELECT DISTINCT
            inspection_date,
            YEAR(inspection_date) AS year,
            MONTH(inspection_date) AS month,
            STRFTIME(inspection_date, '%Y-%m') AS year_month
        FROM inspections
        ORDER BY 1
        """
    )
    for t in ("bi_fact_inspection", "bi_dim_license", "bi_dim_date"):
        con.execute(f"COPY {t} TO '{BI / (t + '.csv')}' (HEADER, DELIMITER ',')")

    chart_monthly(frames["kpi_by_month"])
    chart_types(frames["kpi_by_inspection_type"])
    chart_gaps(frames["kpi_gap_bands"])
    chart_followup(frames["kpi_followup"].iloc[0])
    chart_repeat(frames["kpi_repeat_fail"].iloc[0])

    overall = frames["kpi_overall"].iloc[0]
    follow = frames["kpi_followup"].iloc[0]
    repeat = frames["kpi_repeat_fail"].iloc[0]
    complaint = frames["kpi_complaint_share"].iloc[0]
    source_count = None
    if MANIFEST.exists():
        source_count = json.loads(MANIFEST.read_text(encoding="utf-8")).get("source_count")

    def num(v):
        if pd.isna(v):
            return None
        if isinstance(v, float) and float(v).is_integer():
            return int(v)
        if hasattr(v, "item"):
            v = v.item()
        return v

    summary = {
        "source_count": source_count,
        "inspections": int(overall["inspections"]),
        "row_count_matches_source": source_count == int(overall["inspections"]) if source_count is not None else None,
        "evaluated": int(overall["evaluated"]),
        "fails": int(overall["fails"]),
        "pass": int(overall["pass"]),
        "pass_w_conditions": int(overall["pass_w_conditions"]),
        "not_evaluated": int(overall["not_evaluated"]),
        "fail_rate_evaluated_pct": float(overall["fail_rate_evaluated_pct"]),
        "fail_share_of_all_pct": float(overall["fail_share_of_all_pct"]),
        "usable_licenses": int(overall["usable_licenses"]),
        "no_usable_license": int(overall["no_usable_license"]),
        "complaint_fail_rate_pct": float(complaint["complaint_fail_rate_pct"]),
        "canvass_fail_rate_pct": float(complaint["canvass_fail_rate_pct"]),
        "complaint_type_fails": int(complaint["complaint_type_fails"]),
        "complaint_fails": int(complaint["complaint_fails"]),
        "complaint_share_of_fails_pct": float(complaint["complaint_share_of_fails_pct"]),
        "fails_with_usable_license": int(follow["fails_with_usable_license"]),
        "no_later_inspection": int(follow["no_later_inspection"]),
        "has_later_inspection": int(follow["has_later_inspection"]),
        "clear_followup": int(follow["clear_followup"]),
        "ambiguous_followup": int(follow["ambiguous_followup"]),
        "followup_pass": int(follow["followup_pass"]),
        "followup_pass_w_conditions": int(follow["followup_pass_w_conditions"]),
        "followup_fail": int(follow["followup_fail"]),
        "followup_not_evaluated": int(follow["followup_not_evaluated"]),
        "next_is_reinspection": int(follow["next_is_reinspection"]),
        "median_gap_days": float(follow["median_gap_days"]),
        "avg_gap_days": float(follow["avg_gap_days"]),
        "p90_gap_days": float(follow["p90_gap_days"]),
        "within_14_days": int(follow["within_14_days"]),
        "within_30_days": int(follow["within_30_days"]),
        "over_30_days": int(follow["over_30_days"]),
        "over_90_days": int(follow["over_90_days"]),
        "within_14_of_followed_pct": float(follow["within_14_of_followed_pct"]),
        "next_reinspection_of_followed_pct": float(follow["next_reinspection_of_followed_pct"]),
        "clear_evaluated_followup": int(follow["clear_evaluated_followup"]),
        "followup_fail_rate_pct": float(follow["followup_fail_rate_pct"]),
        "followup_pass_or_conditional_pct": float(follow["followup_pass_or_conditional_pct"]),
        "licenses_with_fail": int(repeat["licenses_with_fail"]),
        "licenses_with_2plus_fails": int(repeat["licenses_with_2plus_fails"]),
        "licenses_with_3plus_fails": int(repeat["licenses_with_3plus_fails"]),
        "fail_inspections_with_usable_license": int(repeat["fail_inspections_with_usable_license"]),
        "fails_on_repeat_licenses": int(repeat["fails_on_repeat_licenses"]),
        "repeat_license_share_of_fails_pct": float(repeat["repeat_license_share_of_fails_pct"]),
        "max_fails_on_one_license": int(repeat["max_fails_on_one_license"]),
        "review_queue_rows": int(len(frames["review_queue"])),
        "review_queue_high": int((frames["review_queue"]["review_priority"] == "High").sum()),
    }
    (TABLES / "pipeline_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    con.close()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
