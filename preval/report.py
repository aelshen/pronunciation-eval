"""Summarize results: pass rate overall, by scenario category, and by each linguistic attribute, with 95% intervals."""
import json, math
from collections import defaultdict
from . import ROOT

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - h) / d), min(1.0, (c + h) / d))

def rate(rows):
    n = len(rows); k = sum(not r["pass"] for r in rows); lo, hi = wilson(k, n)
    return dict(n=n, failed=k, fail_rate=round(k / n, 3) if n else 0, low=round(lo, 3), high=round(hi, 3))

def summarize(system, folder=None):
    folder = folder or ROOT / "runs" / system
    rows = [json.loads(l) for l in open(folder / "results.jsonl")]
    out = dict(system=system, overall=rate(rows), by_scenario={}, by_attribute={}, by_choice={}, by_kind={})
    groups = defaultdict(list)
    for r in rows: groups[r["scenario"]].append(r)
    for sc, rs in groups.items():
        out["by_scenario"][sc] = rate(rs)
        attrs = defaultdict(lambda: defaultdict(list))
        for r in rs:
            for a, v in r["attrs"].items(): attrs[a][v].append(r)
        out["by_attribute"][sc] = {a: {v: rate(x) for v, x in sorted(vals.items(), key=lambda kv: -len(kv[1]))} for a, vals in attrs.items()}
        fails = [r for r in rs if not r["pass"]]
        out["by_choice"][sc] = {k: sum((r.get("chosen") or {}).get("verdict", "unavailable") == k for r in fails) for k in sorted({(r.get("chosen") or {}).get("verdict", "unavailable") for r in fails})}
        out["by_kind"][sc] = {k: sum(r["audio"]["verdict"] == k for r in fails) for k in ("wrong_form", "off_target")}
    (folder / "summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return out, rows

def show(system, min_n=4, folder=None):
    s, rows = summarize(system, folder); o = s["overall"]
    print(f"\n=== {system}: {o['failed']} of {o['n']} items failed ({o['fail_rate']:.0%}, 95% interval {o['low']:.0%} to {o['high']:.0%}) ===")
    for sc, r in sorted(s["by_scenario"].items(), key=lambda kv: -kv[1]["fail_rate"]):
        print(f"\n{sc}: {r['failed']}/{r['n']} failed ({r['fail_rate']:.0%}, {r['low']:.0%}-{r['high']:.0%})   kinds {s['by_kind'][sc]}  front end {s['by_choice'][sc]}")
        for a, vals in s["by_attribute"][sc].items():
            cells = [f"{v}: {x['failed']}/{x['n']}" for v, x in vals.items() if x["n"] >= min_n]
            if len(cells) > 1: print(f"   {a}: " + " | ".join(cells))
