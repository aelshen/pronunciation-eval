"""Prepare the optional calibration exercise from disclosed practice material."""
import argparse
import io
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import wave

import numpy as np

from preval import ROOT, bank
from preval.io import as_json, digest, fingerprint, write
from preval.reference import reference
from preval.turn_pilot import annotation_packet
from preval.turns import rubric_version

PRACTICE = ROOT / "runs/known/audio"
OUT = ROOT / "reports/qa"
SOURCES = ("number-initialism-gps", "borrowed-espresso", "number-exit-number-12b",
           "place-houston-tx", "borrowed-tsunami", "number-unit-psi", "borrowed-valet", "number-number-with-letter-5g")


def make_wav(source, width_ms):
    """Preserve duration. Center the edit on high energy inside a voiced part of the reply."""
    with wave.open(str(source), "rb") as f:
        rate, n, params = f.getframerate(), f.getnframes(), f.getparams()
        if f.getsampwidth() != 2 or f.getnchannels() != 1:
            raise ValueError("Expected a mono PCM16 practice recording")
        x = np.frombuffer(f.readframes(n), dtype="<i2").copy()
    voiced = np.flatnonzero(np.abs(x.astype(float)) > .03 * 32767)
    if not len(voiced) or np.diff(np.flatnonzero(x)).max() > rate*.1:
        raise ValueError("Use a source without internal digital dropouts")
    if not width_ms:
        return source.read_bytes(), None
    width = round(rate*width_ms/1000)
    # Preserve speech on each side and cover the most signal within a central region.
    lower = max(voiced[0]+round(.18*rate), (voiced[0]+voiced[-1]-width)//2-round(.25*rate))
    upper = min(voiced[-1]-width-round(.18*rate), lower+round(.5*rate))
    if lower >= upper:
        raise ValueError("Insufficient speech around proposed edit")
    energy = np.r_[0., np.cumsum(x.astype(float)**2)]
    start = int(lower+np.argmax(energy[lower+width:upper+width]-energy[lower:upper]))
    end = start+width
    fade = round(.005*rate)
    x[start-fade:start] = x[start-fade:start]*np.linspace(1,0,fade)
    x[end:end+fade] = x[end:end+fade]*np.linspace(0,1,fade)
    x[start:end] = 0
    if np.diff(np.flatnonzero(x)).max() < width or not (x[:start].any() and x[end:].any()):
        raise ValueError("Failed controlled edit")
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams(params)
        f.writeframes(x.tobytes())
    return out.getvalue(), [round(start/rate,3), round(end/rate,3)]


def build(out, simulation=False, seed=401):
    items = {r["id"]:r for r in bank.load()}
    guides = json.loads((ROOT/"rubric/audio/controls.json").read_text())["controls"]
    rng = random.Random(seed)
    order = list(SOURCES)
    rng.shuffle(order)
    widths = [550, 650, 750, 600]
    edited = dict(zip(rng.sample(order,len(widths)), widths))
    # Include one hidden copy from each condition, separated from its source by other replies.
    repeats = [next(s for s in order if (s in edited)==arm) for arm in (False,True)]
    rng.shuffle(repeats)
    sequence = order + repeats
    version = "calibration-"+fingerprint([rubric_version(),seed,sequence,edited])[:16]
    tasks, key, first = [], [], {}
    with TemporaryDirectory() as folder:
        folder = Path(folder)
        for i,name in enumerate(sequence):
            stem = name+"__accepted"
            item = items[name]
            if guides[stem]["item"] != name:
                raise ValueError("Use reserved practice recordings only")
            src = PRACTICE/(stem+".wav")
            wav, span = make_wav(src, edited.get(name))
            path = folder/f"{i}.wav"
            path.write_bytes(wav)
            sha = digest(path)
            uid = fingerprint([version, i, sha, item["text"]])[:24]
            region = {"region":item["said_in"]} if item.get("said_in") else {}
            tasks.append(dict(version=version,turn=uid,reference=reference(item),context=region,audio=path.name))
            key.append(dict(turn=uid,source=name,sha256=sha,original=digest(src),script=item["text"],
                            repeat_of=first.get(name),edit_seconds=span))
            first.setdefault(name,uid)
        page = annotation_packet(tasks, folder, calibration="simulation" if simulation else "calibration")
    write(out/"annotation.html",page)
    write(out/"key.json",as_json({"version":version,"seed":seed,"tasks":key}))
    print(f"Prepared {len(tasks)} calibration replies, {len(edited)} controlled speech dropouts, "
          f"{len(first)-len(edited)} unchanged sources and {len(repeats)} repeats.")
    return key


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--simulation",action="store_true")
    parser.add_argument("--seed",type=int,default=401)
    args = parser.parse_args()
    if args.simulation and args.out.resolve()==OUT.resolve():
        parser.error("Give simulated reviewers a separate --out directory.")
    build(args.out,args.simulation,args.seed)
