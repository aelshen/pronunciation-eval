"""Descriptive measurements on a complete reply. No votes or sampling decisions."""
import re
from statistics import median

import numpy as np
import soundfile as sf

from .gaps import CUTOFF_DB, FRAME_MS, REVIEW_MS
from .phones import E2A, base, ipa


def timing(path):
    """Measure internal gaps and stretches between them, leaving out the padding at both ends."""
    x,rate = sf.read(path, always_2d=True)
    size = max(1, round(rate*FRAME_MS/1000))
    frames = len(x)//size
    if frames < 2 or not np.isfinite(x).all():
        raise ValueError(f"Incomplete recording {path}")
    level = np.sqrt(np.mean(x[:frames*size].reshape(frames,-1)**2,axis=1))
    active = np.flatnonzero(level >= level.max()*10**(CUTOFF_DB/20))
    if not level.max() or len(active)<2:
        return dict(status="insufficient_audio",duration_ms=round(1000*len(x)/rate))
    def ms(i):
        return round(1000*int(i)*size/rate)
    def segment(a,b):
        return dict(start_ms=ms(a),end_ms=ms(b),duration_ms=ms(b-a))
    changes = np.diff(active)
    longest = int(changes.argmax())
    gap = segment(active[longest]+1,active[longest+1])
    # Keep even short gaps in the maximum, and use the reporting floor only for the list.
    intervals, stretches = [], []
    begin = active[0]
    for k in np.flatnonzero(changes>1):
        a,b=active[k]+1,active[k+1]
        if ms(b-a)>=REVIEW_MS:
            intervals.append(segment(a,b))
            stretches.append(segment(begin,a))
            begin=b
    stretches.append(segment(begin,active[-1]+1))
    return dict(status="measured",duration_ms=round(1000*len(x)/rate),
                speech_window_ms=ms(active[-1]+1-active[0]),gap_ms=gap["duration_ms"],
                start_ms=gap["start_ms"] if gap["duration_ms"] else None,
                gaps=intervals,longest_stretch=max(stretches,key=lambda s:s["duration_ms"]))


def edit_count(expected,observed):
    """Minimum insertions, deletions and substitutions, each with cost one."""
    prev=list(range(len(observed)+1))
    for i,a in enumerate(expected,1):
        row=[i]
        for j,b in enumerate(observed,1):
            row.append(min(row[-1]+1,prev[j]+1,prev[j-1]+(a!=b)))
        prev=row
    return prev[-1]


def phone_comparison(item, recording, sha):
    """Compare the entire cached phone sequence with complete draft script references."""
    if not recording or recording.get("clip_sha256")!=sha or not recording.get("phones"):
        return dict(status="missing_or_stale_estimate")
    tokens=recording["phones"]
    observed=[E2A.get(re.sub(r"[0-9.ːˑ]","",token)) for token in tokens]
    if None in observed:
        return dict(status="unmapped_sounds",unmapped=sorted({t for t,v in zip(tokens,observed) if v is None}))
    spoken=" ".join(observed).split()
    if not spoken or not item.get("accepted") or any(item.get(k) is None for k in ("prefix_phones","suffix_phones")):
        return dict(status="incomplete_reference_or_estimate")
    options=[]
    for form in item["accepted"]:
        ref=[base(p) for p in [*item["prefix_phones"], *form, *item["suffix_phones"]]]
        if ref:
            distance=edit_count(ref,spoken)
            options.append((distance/len(ref),distance,ref))
    if not options:
        return dict(status="incomplete_reference_or_estimate")
    ratio,n,ref=min(options)
    return dict(status="measured",estimated_ipa=" ".join(tokens),reference_ipa=ipa(ref),
                edits=n,reference_phones=len(ref),estimated_phones=len(spoken),edits_per_reference_phone=round(ratio,4))


def summarize(rows):
    times=[r["timing"] for r in rows if r["timing"]["status"]=="measured"]
    phones=[r["phones"] for r in rows if r["phones"]["status"]=="measured"]
    def middle(values):
        return median(values) if values else None
    return dict(replies=len(rows),timed=len(times),with_gap=sum(bool(t["gaps"]) for t in times),
                without_gap=sum(not t["gaps"] for t in times),
                median_speech_window_ms=middle([t["speech_window_ms"] for t in times]),
                median_longest_stretch_ms=middle([t["longest_stretch"]["duration_ms"] for t in times]),
                with_phone_estimate=len(phones),
                median_phone_distance=middle([r["edits_per_reference_phone"] for r in phones]))
