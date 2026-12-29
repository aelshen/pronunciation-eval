"""Validate the training export, recording sample, prompt manifest and split boundaries."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata
from zipfile import ZipFile, ZIP_DEFLATED

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preval import ROOT, bank, dataset, study as reader
from preval.dataset import train_sample
from preval.experiment import scripts
from preval.io import as_lines, read_lines, write

DATA = ROOT / "data"


def normalize(s):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", s).casefold()))


def frame(row):
    return normalize(row["prefix"]+" "+row["suffix"])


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


def protected_hashes(reports):
    """Use the published reference hashes so an offline checkout needs no model cache."""
    hashes = {r["sha256"] for r in read_lines(reports / "demo/ledger.jsonl")}
    for path in (reports / "learning").glob("*-pairs.jsonl"):
        for r in read_lines(path):
            hashes.update(arm["sha"] for arm in r["arms"].values())
    for task in json.loads((reports / "qa/key.json").read_text())["tasks"]:
        hashes.update((task["original"], task["sha256"]))
    if not hashes:
        raise ValueError("Missing evaluation hashes")
    return hashes


def test_reader_export(train, study):
    # Only the full input sentence and approved spoken expansion enter the fit.
    rows = [dict(text=r["script"], spoken=r["spoken"], split=r["split"]) for r in train]
    model = reader.train(rows)
    if model != reader.train([r for r in study if r["split"] == "train"]):
        raise ValueError("The training download does not reproduce the study reader")
    test = [r for r in study if r["split"] == "challenge"]
    predicted = [reader.normalize(r["text"], model) for r in test]
    actual = [r["prefix"] + r["spoken"] + r["suffix"] for r in test]
    print("Reader fit reproduced. Exact challenge rewrites:", sum(a==p for a,p in zip(actual,predicted)), "of", len(test))
    # Stripping punctuation collapses 1/5 and 1.5. Check sensitivity without fitting on any test rows.
    terms = {normalize(r["target"]) for r in bank.load()}
    near = {r["group"] for r in train if normalize(r["group"]) in terms}
    if near:
        reduced = reader.train([row for r,row in zip(train,rows) if r["group"] not in near])
        same = sum(reader.normalize(r["text"], reduced)==v for r,v in zip(test,predicted))
        print(f"Omit {sorted(near)} with punctuation-insensitive matches in the bank: {same}/{len(test)} challenge predictions unchanged.")


def package(path, examples):
    """Allowlist only the sample, never the test labels, evaluation WAVs or reviewer files."""
    if path.suffix != ".zip":
        raise ValueError("Use a .zip filename")
    path.parent.mkdir(exist_ok=True, parents=True)
    with ZipFile(path, "w", ZIP_DEFLATED) as z:
        z.write(dataset.SUPERVISION, "train/supervision.jsonl")
        z.write(dataset.COLLECTION/"README.md", "README.md")
        z.write(dataset.COLLECTION/"examples.jsonl", "review_only/examples.jsonl")
        for audio in sorted({row["audio_path"] for row in examples}):
            z.write(dataset.COLLECTION/audio, "review_only/"+audio)
    print("Wrote", path)


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--write", action="store_true", help="Refresh train-only labels and evaluation script list")
    arg.add_argument("--sample-zip", type=Path, help="Package only training text and separate review-only examples")
    args = arg.parse_args()
    study = scripts()
    original = bank.load()
    requests = dataset.requests()
    group_count = check_requests(requests, [*original, *study])
    examples = dataset.verify_examples(requests, protected_hashes=protected_hashes(ROOT/"reports"))
    prompts = list(dataset.prompts(original))
    if len({p["file"] for p in prompts}) != len(prompts):
        raise ValueError("Duplicate prompt filename")
    if args.write:
        write(dataset.SUPERVISION, as_lines(train_sample(study)))
        write(dataset.PROMPTS, as_lines(prompts))
    if read_lines(dataset.PROMPTS) != prompts:
        raise ValueError("The recording list is stale. Rebuild with --write.")
    train = dataset.verified_train(study)
    print(f"Evaluation input list contains {len(prompts)} scripts and no answer keys.")
    print("Number reading study", dict(Counter(r["split"] for r in study)))
    print(f"Training export contains {len(train)} sentences in {len(set(t['group'] for t in train))} pairs.")
    test_reader_export(train, study)
    clips = len({r["audio"]["sha256"] for r in examples})
    print(f"Review only: {len(examples)} contexts in {group_count} pairs across six categories, {clips} distinct recordings.")
    print("Proposed allocation only:", dict(Counter(r["proposed_split"] for r in examples)))
    print("Passed spelling, frame, group and recording checks. Related meanings and near duplicates need review.")
    if args.sample_zip:
        package(args.sample_zip, examples)


if __name__ == "__main__":
    main()
