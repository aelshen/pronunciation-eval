"""End-to-end comparison of four ways to read the same sentences in the same voice."""
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np

from . import ROOT, bank, study
from .io import as_json, as_lines, digest, fingerprint, read_lines, write
from .phones import phrase_prons, words
from .recognize import Recognizer
from .runner import measure
from .stats import paired

SRC = ROOT / "data/reading_study"
RUN = ROOT / "runs/reading-study"
REPORT = ROOT / "reports"
ARMS = ["raw", "fixed", "shuffled", "trained"]


def scripts():
    reserved = {it["lemma"] for it in bank.load()}
    frames, values, rows = set(), set(), []
    for split in ("train", "dev", "challenge"):
        for n, (value, a, spoken_a, b, spoken_b) in bank.rows(split + ".tsv", SRC):
            if value in reserved or value in values:
                raise ValueError(f"Split leak for {value}")
            values.add(value)
            for template, spoken, rival in [(a, spoken_a, spoken_b), (b, spoken_b, spoken_a)]:
                mask = " ".join(words(template.lower()))
                if mask in frames or template.count("[X]") != 1:
                    raise ValueError(f"Duplicate or invalid sentence frame: {template}")
                frames.add(mask)
                sentence = template.replace("[X]", f"[{value}]")
                reading = (("date", "fraction") if "/" in value else ("code", "quantity"))[template == b]
                it = bank.item("number", f"study-{value}-{reading}", sentence,
                               bank.spoken(spoken), bank.spoken(rival), {"type": reading},
                               value, [rival] * len(bank.spoken(rival)))
                for side in ("prefix", "suffix"):
                    it[side + "_phones"] = list(phrase_prons(words(it[side]), cap=1)[0])
                it.update(split=split, spoken=spoken, rival=rival, source=f"{split}.tsv:{n}",
                          evidence="authored script", family="slash" if "/" in value else "digits")
                rows.append(it)
    return rows


class Render:
    def __init__(self):
        (RUN / "audio").mkdir(exist_ok=True, parents=True)
        self.voice = None
        self.rec = Recognizer()
        self.version = fingerprint([digest(ROOT / "preval" / p) for p in ("systems.py","recognize.py")] +
                                   [self.rec.snap.name, digest(ROOT/"models/kokoro/voices/af_heart.pt")])

    def score(self, item, text):
        key = fingerprint([self.version, text])[:24]
        wav = RUN / "audio" / (key + ".wav")
        cache = wav.with_suffix(".npz")
        if not (wav.exists() and cache.exists()):
            if self.voice is None:
                from .systems import Kokoro
                import torch
                torch.set_num_threads(4)
                torch.manual_seed(729)
                self.voice = Kokoro()
            self.voice.synth(text, wav)
            phones, times, e = self.rec.analyze(wav)
            np.savez_compressed(cache, phones=phones, emissions=e, sha=digest(wav))
        with np.load(cache) as data:
            if str(data["sha"]) != digest(wav):
                raise ValueError(f"Audio changed for {item['id']}")
            record = measure(item, "kokoro", {"phones": data["phones"].tolist()}, data["emissions"], self.rec.tokens)
        return dict(passed=record["pass"], fit=record["audio"]["fit"], text=text,
                    audio=str(wav.relative_to(ROOT)), sha=digest(wav))


def arm_summary(rows, arm):
    groups = sorted(set(r["target"] for r in rows))
    joint = lambda a: [all(r["arms"][a]["passed"] for r in rows if r["target"] == k) for k in groups]
    passed = lambda a: [r["arms"][a]["passed"] for r in rows]
    exact = sum(r["arms"][arm]["text"] == r["expected"] for r in rows)
    return dict(words=paired(passed("raw"), passed(arm), [r["target"] for r in rows]),
                pairs=paired(joint("raw"), joint(arm), groups), exact=exact if arm != "raw" else None)


def format_ci(x):
    return "unavailable" if x is None else f"{100*x[0]:+.1f} to {100*x[1]:+.1f} points"


def describe(d):
    t = d["challenge"]["trained"]
    p, w, b = t["pairs"], t["words"], d["bank"]
    lines = ["# Can training on context change the result?", "",
             f"On the new challenge, the unmodified voice passed both readings of **{p['before']} of {p['n']}** strings. "
             f"The trained version passed both readings of **{p['after']} of {p['n']}**. "
             f"The paired change was {100*p['delta']:+.1f} percentage points (95% interval {format_ci(p['interval'])}).", "",
             "The change is in the text reader in front of Kokoro. The same voice and audio scorer run in every condition. "
             "The labels teach it when to choose a reading. English number rules supply the possible wordings.", "",
             "| Input to Kokoro | Script choices matched | Clips passed | Both readings passed | Gained clips | Lost clips |",
             "|---|---:|---:|---:|---:|---:|"]
    names = {"raw":"Unchanged text","fixed":"Always date or code","shuffled":"Shuffled training labels","trained":"Trained on paired contexts"}
    for arm, result in d["challenge"].items():
        wi, pi = result["words"], result["pairs"]
        lines.append(f"| {names[arm]} | {result['exact'] if arm != 'raw' else 'No rewrite'} | {wi['after']}/{wi['n']} | {pi['after']}/{pi['n']} | {wi['gains']} | {wi['losses']} |")
    lines += ["", "A satisfactory reading for one sense is a known wrong reading for the other. "
              "The fixed and shuffled controls use the same grammar as the trained reader. Only the context weights change.", "",
              "## What changed on the original bank", "",
              f"{b['changed']} inputs changed. The automatic pass count went from {b['before']}/{b['n']} to "
              f"{b['after']}/{b['n']}. {b['gains']} gained and {b['losses']} regressed. The paired interval was {format_ci(b['interval'])}. "
              "Unchanged inputs reused the existing audio. This comparison is exploratory because we saw the original errors before designing the study.", "",
              "| Original item | Text sent to the voice | Before | After |","|---|---|---|---|"]
    status = lambda v: "Pass" if v else "Flag"
    for r in d["changes"]:
        lines.append(f"| {r['id']} | {r['after']['text']} | {status(r['before']['passed'])} | {status(r['after']['passed'])} |")
    lines += ["", "## How to reproduce it", "",
              f"The sample has {d['sizes']['train']} training sentences, {d['sizes']['dev']} development sentences and "
              f"{d['sizes']['challenge']} challenge sentences. Both readings stay together. A build check rejects repeated values and frames "
              "and overlap with the targets of the original bank across the three splits. The model sees only the input sentence at inference. "
              "The development set was kept separate from fitting.", "",
              "Fit two ridge classifiers on the presence of surrounding words. Use a penalty of 1, no intercept and a fixed tie break "
              "toward dates and codes. One classifier handles slash-separated values and one handles five digits. The test includes "
              "new values and wording, but familiar cue words and the same authored task types. "
              "The comparison reuses identical synthesized texts across arms. Each interval resamples the written values as groups "
              "5,000 times. It does not include model or listener variation.", "",
              "The new challenge is small and designed for this contrast. A screen gain does not establish a gain for listeners, "
              "other number formats, names, or a live speech assistant. Validate with independent listeners before deployment.", "",
              "Run `python -m preval experiment`. The split scripts are in `data/reading_study/`. See `runs/reading-study/comparisons.jsonl` "
              "for each input, expected wording, rendered clip and score. The model and experiment fingerprints are saved alongside it.", ""]
    return "\n".join(lines)


def experiment():
    rows = scripts()
    train = [r for r in rows if r["split"] == "train"]
    models = dict(raw=None, fixed={}, shuffled=study.train(train, shuffle=True), trained=study.train(train))
    signatures = {p.name:digest(p) for p in [*sorted(SRC.glob("*.tsv")),SRC/"DESIGN.md",Path(__file__),ROOT/"preval/study.py"]}
    write(RUN / "spec.json", as_json(dict(sources=signatures, models=models)))
    write(SRC / "sample.jsonl", as_lines([r for r in rows if r["split"] != "challenge"]))
    render = Render()
    sizes = dict(Counter(r["split"] for r in rows))
    print(f"Sentences by split {sizes}. No shared targets or frames.", flush=True)
    results = []
    for item in rows:
        if item["split"] == "train":
            continue
        arms = {arm:render.score(item, study.normalize(item["text"], model)) for arm, model in models.items()}
        results.append(dict(id=item["id"], split=item["split"], family=item["family"], target=item["target"],
                            expected=item["prefix"]+item["spoken"]+item["suffix"], arms=arms))
        if len(results) % 8 == 0:
            print(f"Scored {len(results)} distinct sentences", flush=True)
    write(RUN / "comparisons.jsonl", as_lines(results))
    d = dict(sizes=sizes, specification=fingerprint(signatures), renderer=render.version)
    for split in ("dev","challenge"):
        chosen = [r for r in results if r["split"] == split]
        d[split] = {arm: arm_summary(chosen, arm) for arm in ARMS}
    base = {r["id"]:r for r in read_lines(ROOT / "runs/kokoro/results.jsonl")}
    before, after, lemmas, changes = [], [], [], []
    for it in bank.load():
        text, key = it["text"], it["id"]
        if base[key]["text"] != text:
            raise ValueError("Refresh baseline before comparing")
        new = study.normalize(text, models["trained"])
        prev = base[key]["pass"]
        if text != new:
            now = render.score(it, new)
            changes.append(dict(id=key, before=dict(passed=prev,text=text,audio=f"runs/kokoro/audio/{key}.wav"),after=now))
        before.append(prev)
        after.append(now["passed"] if text != new else prev)
        lemmas.append(it["lemma"])
    d.update(bank=dict(paired(before, after, lemmas), changed=len(changes)), changes=changes,
             baseline=fingerprint([[k,r["pass"],r.get("clip_sha256")] for k,r in base.items()]))
    write(REPORT / "learning.json", as_json(d))
    write(REPORT / "learning.md", describe(d))
    print(describe(d).split("## How")[0])


if __name__ == "__main__":
    experiment()
