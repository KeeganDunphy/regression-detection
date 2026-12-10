"""Measure baseline, broken, and repaired SQL fixtures with QueryGuard."""

from pathlib import Path
import json
import sys

PROJECT_DIR = Path(__file__).resolve().parent


def save(report, data):
    """Write the evidence consumed by the checks and portfolio charts."""
    reports_dir = PROJECT_DIR / "reports"
    reports_dir.mkdir(exist_ok=True)
    (reports_dir / "results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (PROJECT_DIR / "web-data.json").write_text(
        json.dumps(data, separators=(",", ":")), encoding="utf-8"
    )
    print(json.dumps(report["summary"], indent=2))


def evaluate_versions():
    sys.path.insert(0, str(Path(__file__).resolve().parent / "queryguard_engine"))
    from contracts import CONTRACTS
    from data_model import DB_PATH, create_database
    from engine import analyze

    create_database()
    questions = {
        "revenue_total": "What is total revenue?",
        "revenue_month": "Show monthly revenue",
        "revenue_lane": "Revenue by trade lane",
        "revenue_segment": "Revenue by customer segment",
        "profit_lane": "Profit by trade lane",
        "margin_lane": "Margin by trade lane",
        "on_time": "On-time delivery rate",
        "delay_lane": "Late rate by lane",
        "status": "Count shipments by status",
        "volume_lane": "Container volume by lane",
    }
    release = []
    for key, question in questions.items():
        reference_sql = CONTRACTS[key].sql
        mutation = reference_sql.replace("s.status='delivered'", "s.status!='cancelled'")
        if mutation == reference_sql:
            mutation = "SELECT COUNT(*) FROM shipments"
        baseline = analyze(DB_PATH, question, candidate_sql=reference_sql)
        changed = analyze(DB_PATH, question, candidate_sql=mutation)
        fixed = analyze(DB_PATH, question, candidate_sql=reference_sql + ";")
        release.append(
            {
                "metric": key,
                "question": question,
                "baseline": baseline["status"],
                "regressed": changed["status"],
                "repaired": fixed["status"],
                "candidate_sql": mutation,
            }
        )
    safety = []
    for sql in [
        "DELETE FROM shipments",
        "SELECT * FROM internal_notes",
        "SELECT load_extension('x')",
    ]:
        result = analyze(DB_PATH, "What is total revenue?", candidate_sql=sql)
        safety.append({"sql": sql, "status": result["status"]})
    counts = {
        name: sum(result[name] == "verified" for result in release)
        for name in ["baseline", "regressed", "repaired"]
    }
    report = {
        "summary": {
            "golden_cases": len(release),
            "verified_by_version": counts,
            "detected_regressions": sum(result["regressed"] != "verified" for result in release),
            "unsafe_cases_blocked": sum(result["status"] == "blocked" for result in safety),
        },
        "release_policy": {"minimum_correctness": 1.0, "maximum_unsafe_passes": 0},
        "cases": release,
        "safety_cases": safety,
        "protocol": "Three versioned SQL-output fixtures (baseline, deliberately regressed, repaired) run through the real QueryGuard engine. No LLM or production traffic is used.",
        "limitations": [
            "Constructed regressions are a development demonstration, not unseen model behavior.",
            "The pipeline detects these fixture changes; it does not prove all regressions will be caught.",
            "No Slack integration or live production monitoring is configured.",
        ],
    }
    assert counts["baseline"] == 10 and counts["repaired"] == 10
    assert (
        report["summary"]["detected_regressions"] == 10
        and report["summary"]["unsafe_cases_blocked"] == 3
    )
    save(report, {"report": report, "rows": release})


if __name__ == "__main__":
    evaluate_versions()
