import json, math
from pathlib import Path

p = Path(__file__).resolve().parent
r = json.loads((p / "reports/results.json").read_text())
d = json.loads((p / "web-data.json").read_text())
assert all(r.get("checks", {"ok": True}).values()), "A data or split check failed"
assert d["rows"], "No browser evidence rows"
assert r["summary"]["verified_by_version"] == {"baseline": 10, "regressed": 0, "repaired": 10}
assert r["summary"]["unsafe_cases_blocked"] == 3
print("Evidence checks passed")
