"""A portable side-by-side comparison from the verified Kokoro study."""
import base64
import json

import numpy as np
import soundfile as sf

from . import ROOT
from .io import write


def audio_view(arm):
    path = ROOT/arm["path"]
    x, sr = sf.read(path)
    bins = max(1, round(sr*.005))
    y = np.pad(np.abs(x), (0, (-len(x)) % bins)).reshape(-1,bins).max(axis=1)
    return dict(audio=base64.b64encode(path.read_bytes()).decode(),
                wave=np.round(y*100).astype(int).tolist(), duration=round(len(x)/sr*1000),
                start=arm["start_ms"], gap=arm["gap_ms"], passed=arm["word_screen"])


def comparison(rows, summary, out):
    cases = [dict(text=r["text"], item=r["item"], arms={k:audio_view(v) for k,v in r["arms"].items()}) for r in rows]
    data = json.dumps(dict(cases=cases, summary=summary),ensure_ascii=False).replace("<","\\u003c")
    template = (ROOT/"preval/turn_example.html").read_text()
    write(out,template.replace("<!--PAIRS-->",data))
