import json
from collections import defaultdict
from pathlib import Path

for p in sorted((Path(__file__).parent / "results").glob("*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    if d["mode"] == "single":
        continue
    rows = d["rows"]
    n = len(rows)
    both = sum(r["self_passed"] and r["hidden_passed"] for r in rows)
    self_only = sum(r["self_passed"] and not r["hidden_passed"] for r in rows)
    hidden_only = sum(r["hidden_passed"] and not r["self_passed"] for r in rows)
    print(d["mode"], "runs", n, "both", both, "self_only", self_only, "hidden_only", hidden_only, "neither", n - both - self_only - hidden_only)
    if any("tests_valid" in r for r in rows):
        print("  runs whose final test file did not parse:", sum(1 for r in rows if r.get("tests_valid") is False))
    per = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        k = per[r["id"]]
        k[0] += r["hidden_passed"]
        k[1] += r["self_passed"]
        k[2] += 1
    for tid, (h, s, c) in per.items():
        print(f"  {tid:16} hidden {h}/{c}  own {s}/{c}")