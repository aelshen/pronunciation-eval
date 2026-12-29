"""Summarize separate evidence sources. No model check supplies a human answer."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from statistics import median

from . import ROOT
from .io import digest, fingerprint, read_lines
from .library import CATEGORIES, label
from .stats import paired

REQUIRED = ("1.1", "1.2", "1.3", "2.1", "3.1", "3.2", "3.3")
SEVERITIES = ("minor", "moderate", "major", "critical")
# Every assigned script contains spoken words and a meaningful statement or instruction.
ALWAYS = ("1.2", "2.1", "3.1", "3.2")
NAMES = {"1.1":"Contextual reading", "1.2":"Sound accuracy", "1.3":"Word stress",
         "2.1":"Speech clarity", "2.2":"Listening effort", "3.1":"Coherence",
         "3.2":"Ambiguity", "3.3":"Actionability"}


def verdict(answers):
    """Apply the published rule once per reviewer and turn."""
    if any(answers.get(k) == "No" for k in REQUIRED):
        return "Fail"
    if any(answers.get(k) != "Yes" for k in ALWAYS):
        return "Unresolved"
    if any(answers.get(k) not in ("Yes", "Does not apply") for k in REQUIRED):
        return "Unresolved"
    return "Pass"


def review_summary(turns):
    """Keep each rater's denominator separate. Never pool overlapping reviews into passes."""
    reviewers = defaultdict(list)
    for uid, turn in turns.items():
        for row in turn["annotations"]:
            reviewers[row["rater"].strip().casefold()].append((uid, row))
    reports = []
    for idx, rows in enumerate(reviewers.values(), 1):
        counts, questions, effort, severity = Counter(), defaultdict(Counter), Counter(), Counter()
        observations = []
        for uid, row in rows:
            answers = {v["id"]:v["answer"] for v in row["ratings"]}
            decision = verdict(answers)
            counts[decision] += 1
            effort[answers["2.2"]] += 1
            for k in REQUIRED:
                questions[k][answers[k]] += 1
            issues = [p for v in row["ratings"] for p in v.get("problems", [])]
            levels = [p["impact"] for p in issues if p.get("impact")]
            impact = max(levels, key=SEVERITIES.index) if levels else "unspecified"
            if decision == "Fail":
                severity[impact] += 1
            # Limit the report to anonymous answers and coordinates in the known material.
            # A waveform selection alone does not establish which problem it described.
            observations.append(dict(
                turn=uid, decision=decision, answers=answers, impact=impact,
                marked=sorted({w["index"] for p in issues for w in p.get("words", [])}),
                links=[list(v) for v in sorted({tuple(s) for p in issues for s in p.get("spans_seconds", [])})],
            ))
            counts["safety_review"] += bool(row.get("safety_concern", "").strip() or "critical" in levels)
            counts["guide_issue"] += bool(row.get("guide_issue", "").strip())
            counts["other"] += bool(row.get("other", "").strip())
            counts["outside_screen"] += (decision == "Fail" and turns[uid]["word_check"]["passed"])
        reports.append(dict(reviewer=idx, reviewed=len(rows), graded=counts["Pass"]+counts["Fail"],
                            counts=dict(counts), answers=dict(questions), effort=dict(effort),
                            highest_impact=dict(severity), observations=observations))
    return reports


def agreement_counts(pairs):
    """Same binary decision on a common task. Include unknowns only in overlap."""
    counts = Counter(pairs)
    yy, yn, ny, nn = (counts[a,b] for a in ("Yes","No") for b in ("Yes","No"))
    n = yy+yn+ny+nn
    expected = (yy+yn)*(yy+ny) + (ny+nn)*(yn+nn)
    kappa = (n*(yy+nn)-expected)/(n*n-expected) if n>=2 and expected<n*n else None
    return dict(n=n,equal=yy+nn,overlap=sum(counts.values()),yy=yy,yn=yn,ny=ny,nn=nn,kappa=kappa)


def inter_rater(turns):
    people = defaultdict(dict)
    for uid,turn in turns.items():
        for row in turn["annotations"]:
            people[row["rater"].strip().casefold()][uid] = {r["id"]:r["answer"] for r in row["ratings"]}
    results = []
    for (i,a),(j,b) in combinations(enumerate(people.values(),1),2):
        shared = a.keys() & b.keys()
        results.append(dict(a=i,b=j,checks={k:agreement_counts((a[u][k],b[u][k]) for u in shared)
                                            for k in REQUIRED}))
    return results


def compare_systems(lib, systems, turns):
    """Word diagnostics plus matched full-utterance measurements, with all denominators."""
    result = {}
    for system in systems:
        records = lib.runs[system]
        groups = {}
        for cat in CATEGORIES:
            rows = [r for r in records if r["category"] == cat]
            whole = [t for t in turns.values() if t["system"] == system and t["category"] == cat]
            values = [t["phones"]["edits_per_reference_phone"] for t in whole if t["phones"]["status"]=="measured"]
            groups[cat] = dict(n=len(rows), flags=sum(not r["pass"] for r in rows),
                               rival=sum(r["audio"]["verdict"] == "wrong_form" for r in rows),
                               comparable=len(values), median_edits=median(values) if values else None,
                               with_gap=sum(bool(t["timing"].get("gaps")) for t in whole))
        result[system] = dict(name=label(system), total=len(records), flags=sum(not r["pass"] for r in records),
                              categories=groups)
    pairs = []
    for left, right in combinations(systems, 2):
        lookups = [{t["item"]:t for t in turns.values() if t["system"]==s} for s in (left,right)]
        a,b = lookups
        if a.keys() != b.keys():
            raise ValueError("Different script sets")
        keys = sorted(a)
        comparable = [k for k in keys if all(x[k]["phones"]["status"] == "measured" for x in lookups)]
        word = paired([a[k]["word_check"]["passed"] for k in keys],
                      [b[k]["word_check"]["passed"] for k in keys], [a[k]["group"] for k in keys])
        def numbers(rows):
            return [rows[k]["phones"]["edits_per_reference_phone"] for k in comparable]
        deltas = [y-x for x,y in zip(numbers(a), numbers(b), strict=True)]
        drug = [k for k in keys if a[k]["category"] == "drug"]
        flagged = [{k for k in drug if not side[k]["word_check"]["passed"]} for side in (a, b)]
        overlap = dict(n=len(drug), both=len(flagged[0] & flagged[1]),
                       left_only=len(flagged[0] - flagged[1]), right_only=len(flagged[1] - flagged[0]),
                       with_rival=sum(bool(lib.items[k]["wrong"]) for k in drug))
        pairs.append(dict(left=left,right=right,word=word,matched=len(comparable),drug=overlap,
                          left_median=median(numbers(a)) if comparable else None,
                          right_median=median(numbers(b)) if comparable else None,
                          median_paired_change=round(median(deltas),4) if comparable else None,
                          left_lower=sum(v>0 for v in deltas),right_lower=sum(v<0 for v in deltas),
                          ties=sum(v==0 for v in deltas)))
    return dict(systems=result, pairs=pairs)


def collection_signals(items, turns, learning):
    """Explain the proposed collection using this run, without treating flags as labels."""
    outcomes = defaultdict(dict)
    for t in turns.values():
        outcomes[t["item"]][t["system"]] = t["word_check"]["passed"]
    groups = {}
    for category in CATEGORIES:
        pool = [items[key] for key in outcomes if items[key]["category"] == category]
        groups[category] = dict(
            n=len(pool),
            multiple=sum(len(r["accepted"])>1 for r in pool),
            alternative=sum(bool(r["wrong"]) for r in pool),
            stress=sum(r["attrs"].get("what differs")=="stress" for r in pool),
            split_decisions=sum(len(set(outcomes[r["id"]].values()))>1 for r in pool))
    local = {k:outcomes[k] for k in ("place-houston-ny","place-houston-tx","place-mackinac-mi",
                                    "number-abbreviation-ave") if k in outcomes}
    forms = {}
    for kind in ("unit","abbreviation","initialism"):
        keys = [k for k in outcomes if items[k]["category"]=="number" and items[k]["attrs"]["type"]==kind]
        flags = Counter(model for k in keys for model,passed in outcomes[k].items() if not passed)
        forms[kind] = dict(n=len(keys),flags=dict(flags))
    # Include a worked failure only when the detailed results match the current study.
    examples = {}
    for system, study in learning.items():
        rows = [r for r in read_lines(ROOT / "reports/learning" / (system+"-pairs.jsonl"))
                if r["split"]=="challenge"]
        stats = study["challenge"]["trained"]
        correct = [r for r in rows if r["arms"]["trained"]["text"] == r["expected"]]
        if (len(rows)!=stats["words"]["n"] or len(correct)!=stats["exact"] or
                sum(r["arms"]["trained"]["passed"] for r in rows)!=stats["words"]["after"]):
            continue
        miss = next((r for r in rows if r["arms"]["trained"]["text"] != r["expected"]), None)
        examples[system] = dict(
            text_correct_audio_flagged=sum(not r["arms"]["trained"]["passed"] for r in correct),
            missed_reading=(dict(script=miss["arms"]["raw"]["text"], expected=miss["expected"],
                                 rewrite=miss["arms"]["trained"]["text"]) if miss else None))
    return dict(groups=groups, local=local, reader=examples, forms=forms)


def controls(lib):
    """Controlled requests test a known manipulation, not agreement with listeners."""
    path = ROOT / "runs/known/results.jsonl"
    records = read_lines(path)
    if not records:
        return {}
    if len({r["clip"] for r in records}) != len(records):
        raise ValueError("Duplicate control ID")
    check = {r["item"] for r in records if r["kind"] == "accepted"}
    if check != set(lib.items):
        raise ValueError("Rebuild the controls for this script bank")
    results = {}
    for kind in ("accepted","wrong","planted_skipped","planted_cut_short","planted_stutter","planted_pause"):
        rows = [r for r in records if r["kind"] == kind and r["fidelity"]]
        results[kind] = dict(n=len(rows),flags=sum(not r["pass"] for r in rows))
    return results


def studies(inputs):
    results = {}
    src = ROOT/"data/reading_study"
    sources = [*sorted(src.glob("*.tsv")),src/"DESIGN.md",ROOT/"preval/experiment.py",ROOT/"preval/study.py"]
    current = fingerprint({p.name:digest(p) for p in sources})
    for system, sha in inputs.items():
        path = ROOT / "reports/learning" / (system+".json")
        if not path.is_file():
            continue
        info = json.loads(path.read_text())
        if info.get("baseline") == sha and info.get("system") == system and info.get("specification")==current:
            results[system] = dict(sizes=info["sizes"], challenge=info["challenge"], bank=info["bank"])
    return results
