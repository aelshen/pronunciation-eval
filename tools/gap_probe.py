"""Exploratory paired test of punctuation in Kokoro. No change to the official bank or runs."""
import json
from pathlib import Path
import sys
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preval import ROOT, forced
from preval.gaps import longest_gap, measure
from preval.io import read_lines, as_json, digest, write, fingerprint
from preval.phones import to_misaki
from preval.recognize import Recognizer
from preval.score import THETA, WORST
from preval.systems import Kokoro
import soundfile as sf


def probe():
    import torch
    torch.set_num_threads(2)
    voice = Kokoro("af_heart")
    model = voice.pipe.model
    rec = Recognizer()
    pack = voice.pipe.load_voice(voice.voice).to(model.device)
    source = ROOT / "runs/kokoro"
    out = ROOT / "runs/pause-probe"
    (out / "audio").mkdir(parents=True, exist_ok=True)
    rows = []
    data = read_lines(source / "results.jsonl")
    items = {x["id"]:x for x in read_lines(ROOT / "data/items.jsonl")}
    for r in data:
        key, raw = r["id"], r["chosen_raw"]
        it = items[key]
        if not (it["attrs"].get("type")=="abbreviation" and it["target"].endswith(".") and it["suffix"].strip(". ")):
            continue
        if fingerprint(it) != r["item_sha256"] or digest(source/"audio"/(key+".wav")) != r["clip_sha256"]:
            raise ValueError("Regenerate the Kokoro run before probing "+key)
        if raw.count(". ") != 1:
            if ". " in raw:
                raise ValueError("Check which period belongs to " + key)
            continue
        # Check that the final token before the marker is the single abbreviated word.
        before, after = raw.split(". ")
        left, _ = before.rsplit(" ",1)
        if len(left.split())!=len(it["prefix"].split()) or len(after.split())!=len(it["suffix"].split()):
            raise ValueError("Check token boundaries for "+key)
        expanded = left+" "+to_misaki(it["accepted"][0])
        # Kokoro normally picks a style vector by input length. Hold it fixed across all arms.
        style = pack[len(raw)-1]
        row = {"item": key, "text": it["text"], "plan": raw, "arms": {}}
        for arm, plan in [("retained", raw), ("removed", raw.replace(". "," ",1)),
                          ("expanded_retained", expanded+". "+after), ("expanded_removed", expanded+" "+after)]:
            torch.manual_seed(732)
            audio = model(plan, style, 1).detach().cpu().numpy()
            path = out/"audio"/f"{key}__{arm}.wav"
            sf.write(path, audio, 24000)
            x,sr = sf.read(path)
            fit = forced.judge(rec.emissions(path), rec.tokens, it, THETA, cap=WORST)
            row["arms"][arm] = {"path": str(path.relative_to(ROOT)), "sha256": digest(path), "plan":plan,
                                "word_screen":fit["verdict"]=="accepted",
                                **measure(path), "sensitivity_ms": {str(db):longest_gap(x,sr,db)["gap_ms"] for db in (-35,-45)}}
        a,b,c,d = row["arms"].values()
        row["change_ms"] = b["gap_ms"]-a["gap_ms"]
        row["expanded_change_ms"] = d["gap_ms"]-c["gap_ms"]
        print(key, a["gap_ms"], "->", b["gap_ms"], "expanded", c["gap_ms"], "->", d["gap_ms"],flush=True)
        rows.append(row)
    if not rows:
        raise ValueError("No internal periods to compare")
    report = dict(source=digest(source/"results.jsonl"), code=digest(Path(__file__)), metric=digest(ROOT/"preval/gaps.py"),
                  voice=digest(voice.voice), model=digest(ROOT/"models/kokoro/kokoro-v1_0.pth"), rows=rows,
                  recognizer=rec.snap.name, scorer=digest(ROOT/"preval/forced.py"), limits=[THETA,WORST])
    write(out / "pairs.json",as_json(report))
    print("Paired renders:",len(rows),"shorter:",sum(r["change_ms"]<0 for r in rows),
          "median paired change (ms):",median(r["change_ms"] for r in rows))
    print("Paired expanded renders:",len(rows),"shorter:",sum(r["expanded_change_ms"]<0 for r in rows),
          "median paired change (ms):",median(r["expanded_change_ms"] for r in rows))
    for arm in rows[0]["arms"]:
        print(arm,"screen passes",sum(r["arms"][arm]["word_screen"] for r in rows))


if __name__ == "__main__":
    probe()
