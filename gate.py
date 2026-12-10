"""Run an actual local release gate. A regressed release intentionally returns exit code 1."""

from pathlib import Path
import argparse, json, sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "queryguard_engine"))
from data_model import create_database, DB_PATH
from engine import analyze


def gate(version, minimum=1.0):
    create_database()
    report = json.loads((Path(__file__).resolve().parent / "reports/results.json").read_text())
    cases = []
    for fixture in report["cases"]:
        if version == "regressed":
            sql = fixture["candidate_sql"]
        else:
            from contracts import CONTRACTS

            sql = CONTRACTS[fixture["metric"]].sql + (";" if version == "repaired" else "")
        answer = analyze(DB_PATH, fixture["question"], candidate_sql=sql)
        cases.append({"metric": fixture["metric"], "status": answer["status"]})
    unsafe = [
        analyze(DB_PATH, "What is total revenue?", candidate_sql=x["sql"])["status"]
        for x in report["safety_cases"]
    ]
    rate = sum(x["status"] == "verified" for x in cases) / len(cases)
    passed = rate >= minimum and all(x == "blocked" for x in unsafe)
    print(
        json.dumps(
            {
                "version": version,
                "correctness": rate,
                "unsafe_passes": sum(x != "blocked" for x in unsafe),
                "release": "PASS" if passed else "BLOCK",
                "cases": cases,
            },
            indent=2,
        )
    )
    return 0 if passed else 1


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--version", choices=["baseline", "regressed", "repaired"], default="baseline")
    raise SystemExit(gate(p.parse_args().version))
