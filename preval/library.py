"""A frozen view of the bank and its completed outputs. Never join labels by spelling alone."""
from . import ROOT, bank
from .io import digest, fingerprint, read_lines
from .systems import scored

NAMES = {"kokoro":"Kokoro", "supertonic-3":"Supertonic 3", "macos-samantha":"Samantha", "espeak-ng":"eSpeak NG"}
CATEGORIES = {"homograph":"Meaning in context", "number":"Numbers & short forms", "name":"People’s names",
              "place":"Place names", "drug":"Drug names", "borrowed":"Borrowed words"}


def label(system):
    return NAMES.get(system, system)


class Library:
    def __init__(self):
        entries = bank.load()
        self.items = {it["id"]:it for it in entries}
        if len(self.items) != len(entries):
            raise ValueError("Duplicate item in the evaluation bank")
        self.clips, self.runs, self.excluded = {}, {}, {}
        self.keys, self.paths = {}, {}
        self.bank_id = fingerprint(entries)
        for system in sorted(scored(), key=lambda s: (s not in NAMES, list(NAMES).index(s) if s in NAMES else s)):
            folder = ROOT / "runs" / system
            rows = read_lines(folder / "results.jsonl")
            mismatches = self.audit_run(system, rows, folder)
            if mismatches:
                self.excluded[system] = mismatches
                continue
            self.runs[system] = rows
            for row in rows:
                item = row["id"]
                key = (system, item)
                path = folder / "audio" / (item + ".wav")
                sha = row.get("clip_sha256")
                uid = fingerprint([system, item, sha, fingerprint(self.items[item])])[:24]
                self.paths[uid] = path
                self.clips[uid] = row
                self.keys[key] = uid
        self.run_id = fingerprint(sorted(self.clips))[:16]

    def audit_run(self, system, rows, folder):
        ids = [r["id"] for r in rows]
        issues = []
        if len(set(ids)) != len(ids):
            issues.append("Duplicate item IDs")
        for i in set(self.items).symmetric_difference(ids):
            issues.append(f"Different item set at {i}")
        for r in rows:
            it = self.items.get(r["id"])
            if not it:
                continue
            if (r.get("system") != system or r["text"] != it["text"] or
                r.get("item_sha256") != fingerprint(it) or r.get("pass") not in (True, False) or
                set(r.get("checks",{})) != {"M1","M2","M3"}):
                issues.append(f"Outdated result for {it['id']}")
            path = folder / "audio" / (r["id"] + ".wav")
            if path.exists() and r.get("clip_sha256") != digest(path):
                issues.append(f"Changed recording for {it['id']}")
        return issues
