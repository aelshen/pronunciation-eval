"""Synthesis, scoring and durable run records for any registered voice."""
import json
import time
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf

from . import ROOT, forced
from .io import as_json, as_lines, digest, fingerprint, write
from .phones import UNKNOWN, from_espeak, from_misaki, ipa
from .recognize import Recognizer
from .score import THETA, WORST, judge
from .systems import SYSTEMS


def measure(it, system, cache, emissions, tokens):
    """Use the actual unrounded fit values for each check. Keep the old verdict for comparison."""
    rule = judge(from_espeak(cache["phones"]), it)
    known = set(UNKNOWN)
    fit = forced.judge(emissions, tokens, it, THETA, cap=WORST)
    UNKNOWN.intersection_update(known)
    label = ""
    if fit["verdict"] == "wrong_form":
        i = it["wrong"].index(fit["wrong_form"])
        label = it["wrong_labels"][i] if i < len(it["wrong_labels"]) else ""
    audio = dict(rule, rule_verdict=rule["verdict"], verdict=fit["verdict"],
                 fit=round(fit["accepted"], 3), fit_worst=round(fit["accepted_worst"], 3),
                 fit_wrong=None if fit["wrong"] is None else round(fit["wrong"], 3),
                 wrong_label=label, fit_form=fit["accepted_form"], rival_form=fit["wrong_form"])
    chosen = judge(from_misaki(cache["chosen"]), it) if cache.get("chosen") else None
    checks = {"M1": fit["accepted"] <= THETA, "M2": fit["accepted_worst"] <= WORST,
              "M3": None if fit["wrong"] is None else fit["accepted"] <= fit["wrong"]}
    ok = all(value is not False for value in checks.values())
    if ok != (fit["verdict"] == "accepted"):
        raise ValueError(f"Check and verdict disagree on {it['id']}")
    return {**{k: it[k] for k in ("id", "scenario", "category", "attrs", "text", "target", "lemma")},
            "system": system, "accepted_ipa": [ipa(a) for a in it["accepted"]],
            "heard_ipa": ipa(audio["heard"]), "checks": checks, "pass": ok,
            "audio": audio, "chosen": chosen, "chosen_raw": cache.get("chosen"),
            "clip_sha256": cache.get("clip_sha256"), "item_sha256": fingerprint(it)}


def run(system, items, limit=None, *, refresh=False, audio_dir=None):
    if audio_dir is not None:
        audio_dir = Path(audio_dir)
        if system in SYSTEMS:
            raise ValueError("Give supplied audio its own system name")
        destination = ROOT / "runs" / system
        if destination.exists() and not (destination / "supplied-audio").is_file():
            raise ValueError("Output name already used. Choose a different system name.")
        if (destination / "audio").resolve() == audio_dir.resolve():
            raise ValueError("Keep supplied recordings outside the generated audio folder")
        missing = [it["id"] for it in items if not (audio_dir / (it["id"]+".wav")).is_file()]
        if missing:
            raise ValueError(f"Missing {len(missing)} WAVs, starting with {missing[0]}.wav")
        write(destination / "supplied-audio", "Scripted model outputs supplied by the evaluator.\n")
    elif system not in SYSTEMS:
        raise ValueError(f"Unknown system {system!r}. Available systems: {', '.join(SYSTEMS)}")
    if limit is not None and limit < 1:
        raise ValueError("--limit must be positive")
    # A preview never replaces a complete run, including its clips and model cache.
    d = ROOT / "runs" / system
    if limit is not None:
        d = d / "preview"
    (d / "audio").mkdir(parents=True, exist_ok=True)
    cf, ef = d / "synth.json", d / "emissions.npz"
    cache = json.loads(cf.read_text()) if not refresh and cf.exists() else {}
    emissions = {}
    if not refresh and ef.exists():
        with np.load(ef) as saved:
            emissions = dict(saved)
    voice, rec, start = None, Recognizer(), time.monotonic()
    records, dirty = [], False

    def checkpoint():
        nonlocal dirty
        if dirty:
            tmp = d / ".saving.npz"
            np.savez_compressed(tmp, **emissions)
            tmp.replace(ef)
            dirty = False
        write(cf, json.dumps(cache, ensure_ascii=False))

    for n, it in enumerate(items[:limit], 1):
        key = it["id"]
        wav = d / "audio" / f"{key}.wav"
        entry = cache.get(key)
        supplied = audio_dir / wav.name if audio_dir is not None else None
        valid = entry and entry["text"] == it["text"] and wav.is_file()
        if valid and supplied:
            valid = digest(supplied) == entry.get("clip_sha256") == digest(wav)
        if not valid:
            tmp = wav.with_name(".render-" + wav.name)
            if supplied:
                shutil.copyfile(supplied, tmp)
                entry = dict(text=it["text"])
            else:
                voice = voice or SYSTEMS[system]()
                entry = dict(text=it["text"], **voice.synth(it["text"], tmp))
            if not tmp.exists() or not sf.info(tmp).frames:
                raise ValueError(f"Missing or unreadable model output on {key}")
            tmp.replace(wav)
            cache[key] = entry
            emissions.pop(key, None)
        sha = digest(wav)
        if entry.get("clip_sha256", sha) != sha:
            # Never attach stale front-end data or probabilities to replacement audio.
            entry.pop("chosen", None)
            emissions.pop(key, None)
        entry["clip_sha256"] = sha
        if key not in emissions or "phones" not in entry:
            entry["phones"], entry["times"], emissions[key] = rec.analyze(wav)
            dirty = True
        records.append(measure(it, system, entry, emissions[key], rec.tokens))
        if dirty and n % 25 == 0:
            checkpoint()
        if n % 50 == 0:
            print(f"  {system}: {n}/{len(items[:limit])} items, {time.monotonic()-start:.0f}s", flush=True)
    checkpoint()
    if UNKNOWN:
        print("  unmapped phone symbols:", sorted(UNKNOWN))
    write(d / "results.jsonl", as_lines(records))
    version = {p.name: digest(p) for p in Path(__file__).parent.glob("*.py")
               if p.name in ("bank.py", "phones.py", "forced.py", "score.py", "runner.py", "recognize.py", "systems.py", "supertonic.py")}
    write(d / "manifest.json", as_json(dict(system=system, items=len(records), bank=fingerprint(items[:limit]),
          recognizer=rec.snap.name, mean_limit=THETA, worst_limit=WORST, code=fingerprint(version),
          files=version, output=digest(d / "results.jsonl"), preview=limit is not None)))
    return d
