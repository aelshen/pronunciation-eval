"""Forced-alignment scoring: how much worse does the audio fit a given pronunciation than the recognizer's own free choice?

E is frames x vocabulary log-probabilities (float32), tokens maps id to token string."""
import functools
import numpy as np
from .phones import VOWELS, base, from_espeak
from .recognize import SKIP

NEG = -np.inf

@functools.lru_cache(None)
def _expansions(items):
    """ARPAbet expansion -> token ids. Special tokens are left out (from_espeak would spell out '<pad>')."""
    out = {}
    for i, t in items:
        if t not in SKIP: out.setdefault(tuple(from_espeak([t])), []).append(i)
    return out

def _allowed(ref, i, carrier):
    """Single phones accepted at reference position i."""
    p = ref[i]; r = base(p); nxt = base(ref[i + 1]) if i + 1 < len(ref) else None
    out = {r}
    if r == "T": out |= {"DX", "Q"}
    if r == "D": out.add("DX")
    if r in ("AA", "AO"): out |= {"AA", "AO"}
    if not carrier and r in VOWELS and p.endswith("0"): out |= {"AH", "IH", "UH"}   # an unstressed vowel may be schwa-like for free
    if nxt == "R":
        for group in ({"IH", "IY"}, {"EH", "AE", "EY"}, {"UH", "AO", "UW", "OW", "AA"}):
            if r in group: out |= group
    if r == "N" and nxt in ("K", "G"): out.add("NG")
    if r == "ER": out.add("R")
    if carrier and r in VOWELS: out |= VOWELS
    return out

def _reduced(p): return p.endswith("0") and base(p) in ("AH", "IH", "UH")

def _arcs(ref, t0, t1, tokens):
    """(start, end, token ids) for every usable arc. A merged arc never crosses the target's boundary."""
    exp = _expansions(tuple(tokens.items()))
    region = lambda i: 0 if i < t0 else 1 if i < t1 else 2
    arcs = []
    for i in range(len(ref)):
        carrier = region(i) != 1
        ok = _allowed(ref, i, carrier)
        ids = [v for x in ok for v in exp.get((x,), ())]
        if ids: arcs.append((i, i + 1, ids))
        if i + 1 >= len(ref) or region(i) != region(i + 1): continue
        a, b = ref[i], base(ref[i + 1])
        ids = [v for x in ok for v in exp.get((x, b), ())]
        if (_reduced(a) and b == "R") or (base(a) == "R" and _reduced(ref[i + 1])): ids += exp.get(("ER",), [])
        if a == "AH0" and b in ("N", "L", "M"): ids += exp.get((b,), [])
        if carrier and base(a) in VOWELS and b == "R": ids += exp.get(("R",), [])
        if ids: arcs.append((i, i + 2, ids))
    covered = {k for s, e, _ in arcs for k in range(s, e)}
    for k, p in enumerate(ref):
        if k not in covered: raise ValueError(f"no recognizer token can stand for phone {p!r} (position {k} of {' '.join(ref)})")
    return arcs

def _viterbi(S, blank, arcs, n):
    """S is frames x arcs, blank is per frame. Returns the arc index of each frame on the best path, -1 for blank."""
    T, m = len(blank), len(arcs)
    start = np.array([a[0] for a in arcs])
    # arcs ending at each position: at most two; index m is a dummy that is never reachable
    into = np.full((n + 1, 2), m)
    for k, (_, e, _) in enumerate(arcs):
        into[e, 0 if into[e, 0] == m else 1] = k
    A = np.full(m + 1, NEG); B = np.full(n + 1, NEG); B[0] = blank[0]
    A[:m][start == 0] = S[0][start == 0]
    backA = np.zeros((T, m), dtype=np.int32); backB = np.zeros((T, n + 1), dtype=np.int32)   # previous state: arc index, or -1-k for blank at k
    own, waiting, row = np.arange(m), -1 - np.arange(n + 1), np.arange(n + 1)
    for t in range(1, T):
        pair = A[into]; pick = pair.argmax(1)
        ended, who = pair[row, pick], into[row, pick]
        cand = np.stack([A[:m], B[start], ended[start]])
        c = cand.argmax(0)
        backA[t] = np.choose(c, [own, -1 - start, who[start]])
        backB[t] = np.where(ended > B, who, waiting)
        A[:m] = S[t] + cand[c, own]
        B = blank[t] + np.maximum(B, ended)
    finals = [(B[n], -1 - n)] + [(A[k], int(k)) for k in into[n] if k < m]
    best, state = max(finals)
    if not np.isfinite(best): raise ValueError("no path: the clip is too short for this reference")
    path = np.empty(T, dtype=np.int32)
    for t in range(T - 1, -1, -1):
        path[t] = state
        if t: state = int(backA[t, state] if state >= 0 else backB[t, -1 - state])
    return np.where(path >= 0, path, -1)

def rescale(E, temperature):
    E = np.asarray(E, dtype=np.float32)
    if temperature == 1.0: return E
    E = E / temperature
    E = E - E.max(1, keepdims=True)
    return E - np.log(np.exp(E).sum(1, keepdims=True))

def score(E, tokens, item, form, temperature=1.0):
    E = rescale(E, temperature)
    blank_id = next(i for i, t in tokens.items() if t == "<pad>")
    pre, suf = list(item["prefix_phones"]), list(item["suffix_phones"])
    ref, t0, t1 = pre + list(form) + suf, len(pre), len(pre) + len(form)
    arcs = _arcs(ref, t0, t1, tokens)
    S = np.stack([E[:, ids].max(1) for _, _, ids in arcs], 1)
    path = _viterbi(S, E[:, blank_id], arcs, len(ref))
    got = np.where(path >= 0, S[np.arange(len(E)), np.maximum(path, 0)], E[:, blank_id])
    gap = E.max(1) - got
    before = [t for t, k in enumerate(path) if k >= 0 and arcs[k][1] <= t0]
    after = [t for t, k in enumerate(path) if k >= 0 and arcs[k][0] >= t1]
    f0, f1 = before[-1] + 1 if before else 0, after[0] - 1 if after else len(E) - 1
    inside = float(gap[f0:f1 + 1].sum())
    # worst single sound: consecutive frames on the same arc (or blank) form one run
    segs, cur, last = [], 0.0, None
    for t in range(f0, f1 + 1):
        if path[t] != last and last is not None: segs.append(cur); cur = 0.0
        cur += float(gap[t]); last = path[t]
    segs.append(cur)
    return dict(gap=inside, per_phone=inside / len(form), worst=max(segs), frames=(f0, f1), total=float(gap.sum()))

def decide(accepted, wrong, theta, worst=None, cap=None):
    if accepted <= theta and (cap is None or worst <= cap) and (wrong is None or accepted <= wrong): return "accepted"
    return "wrong_form" if wrong is not None and wrong <= theta else "off_target"

def judge(E, tokens, item, theta, temperature=1.0, cap=None):
    E = rescale(E, temperature)
    def lowest(forms):
        scored = ((score(E, tokens, item, f), list(f)) for f in forms)
        return min(((r["per_phone"], f, r["worst"]) for r, f in scored), default=(None, None, None))
    a, af, aw = lowest(item["accepted"]); w, wf, ww = lowest(item["wrong"])
    return dict(verdict=decide(a, w, theta, aw, cap), accepted=a, wrong=w, accepted_worst=aw, wrong_worst=ww, accepted_form=af, wrong_form=wf)

def _checks():
    import json
    from . import ROOT, bank
    from .recognize import SNAPS
    snap = next(p for p in sorted(SNAPS.iterdir()) if (p / "config.json").exists() and (p / "vocab.json").exists())
    tokens = {i: t for t, i in json.load(open(snap / "vocab.json")).items()}
    print("pad_token_id in config:", json.load(open(snap / "config.json"))["pad_token_id"], "| token:", repr(tokens[0]))
    items = {it["id"]: it for it in bank.load()}
    z = np.load(ROOT / "runs/kokoro/emissions.npz")
    E = lambda i: z[i].astype(np.float32)
    iid = "homograph-wind-turn"
    ids = E(iid).argmax(1).tolist()
    heard = [tokens[v] for n, v in enumerate(ids) if (n == 0 or ids[n - 1] != v) and tokens[v] not in SKIP]
    ref = [p + "1" if p in VOWELS else p for p in from_espeak(heard)]
    r = score(E(iid), tokens, dict(prefix_phones=[], suffix_phones=[]), ref)
    print(f"1. {iid}, reference = greedy decode ({' '.join(ref)}): total={r['total']:.6f}")
    print(f"2. {iid}, best guess: {' '.join(heard)}")
    for name, form in (("accepted", "W AY1 N D"), ("wrong", "W IH1 N D")):
        r = score(E(iid), tokens, items[iid], form.split())
        print(f"   {name} {form}: per_phone={r['per_phone']:.3f} frames={r['frames']}")
    iid = "number-measure-5"
    print(f"3. {iid}: {items[iid]['text']!r} target {items[iid]['target']!r}")
    for f in items[iid]["accepted"]:
        r = score(E(iid), tokens, items[iid], f)
        print(f"   accepted {' '.join(f)}: per_phone={r['per_phone']:.3f} frames={r['frames']}")

if __name__ == "__main__": _checks()
