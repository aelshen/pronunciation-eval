"""Check the trainable sample and the separate list of unverified collection requests."""
from collections import Counter, defaultdict
import argparse
import csv
import json
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preval import ROOT, bank
from preval.experiment import scripts
from preval.io import as_lines, write

DATA = ROOT / "data"


def normalize(s):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", s).casefold()))


def frame(row):
    return normalize(row["prefix"]+" "+row["suffix"])


def train_sample(study):
    for r in study:
        if r["split"] != "train":
            continue
        yield dict(id=r["id"], group=r["target"], split="train", locale="en-US", script=r["text"],
                   interpretation=r["attrs"]["type"], spoken=r["spoken"], contrast=r["rival"],
                   expected_reply=r["prefix"] + r["spoken"] + r["suffix"],
                   provenance="authored text", source=r["source"])


def check_requests(requests, protected):
    """For the proposed collection, reject exact text, frame or spelling leaks and split pairs."""
    protected_terms = {normalize(r[key]) for r in protected for key in ("lemma", "target")}
    protected_frames = {frame(r) for r in protected}
    protected_scripts = {normalize(r["text"]) for r in protected}
    owner, groups, categories = {}, defaultdict(set), set()
    for n,row in enumerate(requests, 2):
        if None in row or not all(v and v.strip() for v in row.values()):
            raise ValueError(f"Missing or extra field at request line {n}")
        split, group = row["split"], row["group"]
        if split not in {"dev", "train"}:
            raise ValueError(f"Proposed collection has no test split at line {n}")
        match = re.fullmatch(r"([^\[\]]*)\[([^\[\]]+)\]([^\[\]]*)",row["intended_reply"])
        if not match:
            raise ValueError(f"Mark the contrast in one pair of brackets at line {n}")
        a, target, b = match.groups()
        value, mask = normalize(target), normalize(a+" "+b)
        if (value in protected_terms or mask in protected_frames or
                normalize(a+target+b) in protected_scripts):
            raise ValueError(f"Overlap with an existing set at request line {n}")
        for field, key in (("group",group), ("value",value), ("frame",mask)):
            if owner.setdefault((field,key),split) != split:
                raise ValueError(f"Split leak in {field} at request line {n}")
        if row["condition"] in groups[group]:
            raise ValueError(f"Repeated condition at request line {n}")
        groups[group].add(row["condition"])
        categories.add(row["category"])
    if any(len(pair) != 2 for pair in groups.values()) or set(bank.SCENARIO) != categories:
        raise ValueError("Require two distinct conditions per group and all six categories")
    return len(groups)


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--write", action="store_true", help="Update the training-only JSONL")
    args = arg.parse_args()
    study = scripts()
    sample = DATA / "reading_study" / "supervision.jsonl"
    train = list(train_sample(study))
    with (DATA / "collection/requests.psv").open(newline="") as stream:
        requests = list(csv.DictReader(stream, delimiter="|"))
    group_count = check_requests(requests, [*bank.load(), *study])
    if args.write:
        write(sample,as_lines(train))
    if sample.read_text() != as_lines(train):
        raise ValueError("Training-only export is stale. Rebuild with --write.")
    print("Number reading study", dict(Counter(r["split"] for r in study)))
    print(f"Training export contains {len(train)} sentences in {len(set(t['group'] for t in train))} pairs.")
    print(f"Collection requests only: {len(requests)} scripts in {group_count} pairs covering all six categories.")
    print("Passed exact spelling, frame and split checks. Related meanings and near duplicates need review.")


if __name__ == "__main__":
    main()
