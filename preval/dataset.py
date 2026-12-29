"""Small, auditable dataset exports for the output-side pronunciation task."""
from collections import Counter
import csv
import re
import wave

from . import ROOT, bank
from .io import digest, fingerprint, read_lines

DATA = ROOT / "data"
COLLECTION = DATA / "collection"
PROMPTS = DATA / "prompts.jsonl"
SUPERVISION = DATA / "reading_study" / "supervision.jsonl"
VOICE = "am_michael"


def prompts(items):
    """Only text and allowed context are model inputs. The filename is a join key."""
    for item in items:
        yield dict(file=item["id"]+".wav", text=item["text"],
                   context={"region":item["said_in"]} if item.get("said_in") else {})


def train_sample(study):
    """Only training examples may enter a learner download."""
    for r in study:
        if r["split"] == "train":
            yield dict(id=r["id"], group=r["target"], split="train", locale="en-US", script=r["text"],
                       interpretation=r["attrs"]["type"], spoken=r["spoken"], contrast=r["rival"],
                       expected_reply=r["prefix"] + r["spoken"] + r["suffix"],
                       provenance="authored text", source=r["source"])


def verified_train(study, path=SUPERVISION):
    train = read_lines(path)
    if not train or train != list(train_sample(study)):
        raise ValueError("Training export differs from the training split. Run tools/check_dataset.py --write.")
    return train


def requests():
    with (COLLECTION / "requests.psv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="|"))


def plan(rows):
    """Keep the intended meaning distinct from what a listener reports hearing."""
    for r in rows:
        group, condition = r["group"], r["condition"]
        match = re.fullmatch(r"([^\[\]]*)\[([^\[\]]+)\]([^\[\]]*)", r["intended_reply"])
        if not match:
            raise ValueError(f"Expected a single focus span in {group}/{condition}")
        left, target, right = match.groups()
        text = left + target + right
        # A text-only synthesizer cannot see the context. Identical inputs get one asset.
        source = fingerprint([VOICE, text])[:20]
        yield dict(id=group+"-"+condition, pair=group, condition=condition,
                   proposed_split=r["split"], category=r["category"], locale="en-US",
                   script=text, context=r["available_context"], provenance="authored scenario",
                   focus=dict(text=target, start=len(left), end=len(left)+len(target)),
                   intent=r["meaning_or_expansion"], continuation=bool(right.strip(" .")) if r["category"]=="number" else None,
                   risk_to_check=r["risk_to_check"], verify_with=r["verify_with"],
                   audio_path="audio/"+source+".wav",
                   release="review_only", reference_status="unverified", accepted_readings=[],
                   human_reviews=[], approved_for_training=False)


def attach_audio(example, folder=COLLECTION):
    file = folder / example["audio_path"]
    if not file.is_file():
        raise ValueError("Missing candidate recording "+file.name)
    with wave.open(str(file),"rb") as wav:
        if not wav.getnframes() or wav.getsampwidth()!=2 or wav.getnchannels()!=1:
            raise ValueError("Expected complete mono PCM16 speech in "+file.name)
        rate = wav.getframerate()
        frames = wav.getnframes()
        pcm = wav.readframes(frames)
        if len(pcm)!=frames*2 or not any(pcm):
            raise ValueError("Silent or truncated candidate "+file.name)
    return dict(**example, audio=dict(source="synthetic model output", model="Kokoro-82M",
        voice=VOICE, input="script only", sha256=digest(file), sample_rate=rate,
        duration_ms=round(1000*frames/rate)))


def verify_examples(rows, directory=COLLECTION, protected_hashes=()):
    """Rebuild metadata from the source and actual bytes. Never promote a clip on a score."""
    actual = read_lines(directory/"examples.jsonl")
    expected = [attach_audio(row,directory) for row in plan(rows)]
    if not expected or actual != expected:
        raise ValueError("Candidate text, audio, labels or review status changed. Check the collection manifest.")
    ids = set()
    owners = {}
    for r in actual:
        sha = r["audio"]["sha256"]
        if r["id"] in ids or sha in protected_hashes:
            raise ValueError("Duplicate ID or evaluation audio in the collection")
        ids.add(r["id"])
        family = (r["pair"],r["proposed_split"],r["script"])
        if owners.setdefault(sha,family) != family:
            raise ValueError("Recording reused across distinct scripts or groups")
    return actual


def report_sample():
    """Ship only the training labels and review examples. No held-out labels enter the UI."""
    from .experiment import scripts
    study = scripts()
    train = verified_train(study)
    sizes = Counter(r["split"] for r in study)
    splits = {split:dict(pairs=n//2, replies=n) for split,n in sizes.items()}
    examples=verify_examples(requests())
    return dict(train=train, splits=splits, candidates=examples, bank_size=len(bank.load()),
                planned=dict(Counter(r["proposed_split"] for r in examples)))
