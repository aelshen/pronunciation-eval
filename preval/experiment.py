"""End-to-end comparison of four ways to read the same sentences in the same voice."""
from collections import Counter
from pathlib import Path

import numpy as np

from . import ROOT, bank, study
from .io import as_json, as_lines, digest, fingerprint, read_lines, write
from .phones import phrase_prons, words
from .recognize import Recognizer
from .runner import measure
from .stats import paired
from .systems import SYSTEMS
from .turn_signals import phone_comparison
from .library import label

SRC = ROOT / "data/reading_study"
RUN = ROOT / "runs/reading-study"
REPORT = ROOT / "reports/learning"
ARMS = ["raw", "fixed", "shuffled", "trained"]


def scripts():
    original = bank.load()
    reserved = {it["lemma"] for it in original}
    frames = {" ".join(words((it["prefix"]+" "+it["suffix"]).lower())) for it in original}
    values, rows = set(), []
    for split in ("train", "dev", "challenge"):
        for n, (value, a, spoken_a, b, spoken_b) in bank.rows(split + ".tsv", SRC):
            if value in reserved or value in values:
                raise ValueError(f"Split leak for {value}")
            values.add(value)
            if study.expansions(value) != (spoken_a, spoken_b):
                raise ValueError(f"The fixed grammar and the labels differ for {value}")
            for template, spoken, rival in [(a, spoken_a, spoken_b), (b, spoken_b, spoken_a)]:
                mask = " ".join(words(template.replace("[X]", " ").lower()))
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
    """Use the same waveform whenever two conditions send identical text."""

    def __init__(self, system):
        self.system = system
        self.audio = RUN / system / "audio"
        self.audio.mkdir(exist_ok=True, parents=True)
        self.voice = None
        self.rec = Recognizer()
        assets = [ROOT / "preval" / p for p in ("systems.py", "recognize.py")]
        if system == "kokoro":
            assets.extend([ROOT/"models/kokoro/voices/af_heart.pt", ROOT/"models/kokoro/kokoro-v1_0.pth"])
        elif system == "supertonic-3":
            assets.extend([ROOT/"preval/supertonic.py", ROOT/"models/supertonic-3/voice_styles/F1.json"])
            assets.extend(sorted((ROOT/"models/supertonic-3/onnx").glob("*")))
        self.version = fingerprint(["paired-text-v1", system, self.rec.snap.name, [digest(p) for p in assets]])

    def score(self, item, text):
        key = fingerprint([self.version, text])[:24]
        wav = self.audio / (key + ".wav")
        cache = wav.with_suffix(".npz")
        if not (wav.exists() and cache.exists()):
            if self.voice is None:
                self.voice = SYSTEMS[self.system]()
            if self.system == "kokoro":
                import torch
                torch.set_num_threads(2)
                torch.manual_seed(729)
            self.voice.synth(text, wav)
            phones, _, emissions = self.rec.analyze(wav)
            np.savez_compressed(cache, phones=phones, emissions=emissions, sha=digest(wav))
        with np.load(cache) as data:
            sha = str(data["sha"])
            if sha != digest(wav):
                raise ValueError(f"Audio changed for {item['id']}")
            entry = dict(phones=data["phones"].tolist(), clip_sha256=sha)
            record = measure(item, self.system, entry, data["emissions"], self.rec.tokens)
            distance = phone_comparison(item, entry, sha)
        return dict(passed=record["pass"], fit=record["audio"]["fit"], text=text,
                    audio=str(wav.relative_to(ROOT)), sha=sha, full_reply=distance)


def arm_summary(rows, arm):
    groups = sorted(set(r["target"] for r in rows))
    if not all(sum(r["target"] == k for r in rows) == 2 for k in groups):
        raise ValueError("Every evaluated value needs both readings")

    def joint(condition):
        return [all(r["arms"][condition]["passed"] for r in rows if r["target"] == k) for k in groups]

    def passed(condition):
        return [r["arms"][condition]["passed"] for r in rows]

    exact = sum(r["arms"][arm]["text"] == r["expected"] for r in rows)
    comparable = [r for r in rows if all(c["full_reply"]["status"] == "measured" for c in r["arms"].values())]
    edits = [r["arms"][arm]["full_reply"]["edits_per_reference_phone"] for r in comparable]
    return dict(full_reply_n=len(comparable), mean_edit_rate=round(sum(edits)/len(edits), 4) if edits else None,
                words=paired(passed("raw"), passed(arm), [r["target"] for r in rows]),
                pairs=paired(joint("raw"), joint(arm), groups), exact=exact if arm != "raw" else None)


def describe(d):
    t = d["challenge"]["trained"]
    p, b = t["pairs"], d["bank"]
    name = label(d["system"])
    lines = [f"# Does learning from context help {name}?", "",
             f"With the original script, both readings passed for **{p['before']} of {p['n']}** written values. "
             f"After training a text reader, both passed for **{p['after']} of {p['n']}**. "
             f"The paired change was {100*p['delta']:+.1f} percentage points "
             f"(95% interval {p['interval'][0]*100:+.1f} to {p['interval'][1]*100:+.1f}).", "",
             "The text reader selects a meaning from the surrounding words. A fixed English grammar writes out the number. "
             "The speech model and acoustic scorer stay fixed. All audio is machine-generated.", "",
             "| Input | Exact choices | Replies passing the word check | Both readings passed | Gained replies | Lost replies | Mean edits per sound |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    names = dict(raw="Unchanged text", fixed="Always date or code",
                 shuffled="Shuffled labels", trained="Paired context labels")
    for arm, result in d["challenge"].items():
        wi, pi = result["words"], result["pairs"]
        rate = result["mean_edit_rate"]
        lines.append(f"| {names[arm]} | {result['exact'] if arm != 'raw' else 'No rewrite'} | "
                     f"{wi['after']}/{wi['n']} | {pi['after']}/{pi['n']} | {wi['gains']} | {wi['losses']} | "
                     f"{rate if rate is not None else 'Unavailable'} |")
    lines += ["", f"All conditions use the same {t['full_reply_n']} replies with complete sound estimates for the last column. "
              "Lower values indicate a closer match to the entire script. The sound measure ignores stress. "
              "The paired pass measure uses the specific number in each sentence.", "",
              "## Check against the original scripts", "",
              f"Only {b['changed']} inputs qualified. The word check passed {b['before']}/{b['n']} before "
              f"and {b['after']}/{b['n']} after. {b['gains']} gained and {b['losses']} regressed. "
              "The original set informed the design, so these changes are exploratory.", "",
              "| Original input | Text sent after training | Before | After |", "|---|---|---|---|"]
    for row in d["changes"]:
        status = ["Flag", "Pass"]
        lines.append(f"| {row['before']['text']} | {row['after']['text']} | "
                     f"{status[row['before']['passed']]} | {status[row['after']['passed']]} |")
    sizes = d["sizes"]
    lines += ["", "## Method", "",
              f"Use {sizes['train']} training sentences and set aside {sizes['dev']} for development and {sizes['challenge']} "
              "for the paired challenge. Written values and sentence frames stay disjoint. "
              "Fit one ridge classifier per number family using the surrounding words, with penalty 1 and no intercept. "
              "The fixed reader and ties choose the date or code. The shuffled control uses one fixed permutation within families. "
              "Reuse identical audio across identical inputs. The paired interval resamples written values as groups 5,000 times.", "",
              "This is a small authored challenge with familiar cue words. The Kokoro challenge was previously inspected. "
              "Testing the same text reader on a second voice checks transfer across voices. Independent listening remains necessary.", "",
              f"[Per-reply results]({d['system']}-pairs.jsonl) · [Data design](../../data/reading_study/DESIGN.md)", ""]
    return "\n".join(lines)


def experiment(system="kokoro"):
    if system not in ("kokoro", "supertonic-3"):
        raise ValueError("Choose kokoro or supertonic-3 for the paired study")
    run = RUN / system
    rows = scripts()
    train = [r for r in rows if r["split"] == "train"]
    models = dict(raw=None, fixed={}, shuffled=study.train(train, shuffle=True), trained=study.train(train))
    sources = [*sorted(SRC.glob("*.tsv")), SRC/"DESIGN.md", Path(__file__), ROOT/"preval/study.py"]
    signatures = {p.name:digest(p) for p in sources}
    write(run/"spec.json", as_json(dict(sources=signatures, models=models)))
    write(SRC/"sample.jsonl", as_lines([r for r in rows if r["split"] != "challenge"]))
    render = Render(system)
    sizes = dict(Counter(r["split"] for r in rows))
    print(f"{system} sentences by split {sizes}. No shared targets or frames.", flush=True)
    results = []
    for item in rows:
        if item["split"] == "train":
            continue
        arms = {arm:render.score(item, study.normalize(item["text"], model)) for arm, model in models.items()}
        results.append(dict(id=item["id"], split=item["split"], family=item["family"], target=item["target"],
                            expected=item["prefix"]+item["spoken"]+item["suffix"], arms=arms))
        if len(results) % 8 == 0:
            print(f"Scored {len(results)} distinct sentences", flush=True)
    write(run/"comparisons.jsonl", as_lines(results))
    d = dict(system=system, sizes=sizes, specification=fingerprint(signatures), renderer=render.version)
    for split in ("dev", "challenge"):
        chosen = [r for r in results if r["split"] == split]
        d[split] = {arm: arm_summary(chosen, arm) for arm in ARMS}

    base_file = ROOT / "runs" / system / "results.jsonl"
    base = {r["id"]:r for r in read_lines(base_file)}
    before, after, lemmas, changes = [], [], [], []
    for it in bank.load():
        text, key = it["text"], it["id"]
        if key not in base or base[key]["item_sha256"] != fingerprint(it):
            raise ValueError("Run the full baseline for "+system+" before comparing")
        new = study.normalize(text, models["trained"])
        prev = base[key]["pass"]
        updated = prev
        if text != new:
            now = render.score(it, new)
            updated = now["passed"]
            changes.append(dict(id=key, before=dict(passed=prev,text=text), after=now))
        before.append(prev)
        after.append(updated)
        lemmas.append(it["lemma"])
    d.update(bank=dict(paired(before, after, lemmas), changed=len(changes)), changes=changes, baseline=digest(base_file))
    write(REPORT/(system+".json"), as_json(d))
    write(REPORT/(system+"-pairs.jsonl"), as_lines(
        dict(id=r["id"], split=r["split"], target=r["target"], expected=r["expected"],
             arms={arm:dict(text=v["text"], passed=v["passed"], sha=v["sha"],
                            full_reply=v["full_reply"].get("edits_per_reference_phone"))
                   for arm,v in r["arms"].items()}) for r in results))
    write(REPORT/(system+".md"), describe(d))
    print(describe(d).split("## Method")[0])
    return d
