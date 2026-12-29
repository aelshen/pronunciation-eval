"""Decide, for one item, whether the phones heard (or chosen) match an accepted form, a known wrong form, or neither."""
from . import phones
from .phones import VOWELS, base, locate

TAU = 0.2   # at most one phone in five may differ from a form for it to count as a match
THETA = 0.85   # pass line for the fit scorer: fewest false alarms while keeping the rules scorer's catch rate on Kokoro (tools/calibrate_forced.py)
WORST = 5.0   # no single sound may fit worse than this; without it one wrong sound in a long word hides in the average

def stress_of(seq):
    """Position of the primary stress among a sequence's vowels, or None if it has none or more than one."""
    v = [p for p in seq if base(p) in VOWELS]; i = [k for k, p in enumerate(v) if p.endswith("1")]
    return (len(v), i[0]) if len(i) == 1 else None

def judge(hyp_in, item):
    """hyp_in may carry stress digits (a front end reports them; a recognizer does not)."""
    hyp = [base(h) for h in hyp_in]; has_stress = any(h != b for h, b in zip(hyp_in, hyp))
    phones.RELAXED = has_stress   # a recognizer cannot hear stress, so there an unstressed vowel's quality is the only cue left
    pre, suf = tuple(item["prefix_phones"]), tuple(item["suffix_phones"])
    forms = [("accepted", tuple(f), "") for f in item["accepted"]] + [("wrong", tuple(f), l) for f, l in zip(item["wrong"], item["wrong_labels"] + [""] * 99)]
    best, ok_stress, cost = {}, [], None
    for kind, f, label in forms:
        total, inside, lo, hi = locate(pre + f + suf, hyp, len(pre), len(pre) + len(f)); d = inside / len(f)
        if kind not in best or d < best[kind][0]: best[kind] = (d, f, label, lo, hi)
        if cost is None or total < cost[0]: cost = (total, lo, hi)
        if kind == "accepted" and d <= TAU and has_stress and stress_of(f):
            got = stress_of(hyp_in[lo:hi]); ok_stress.append(got is None or got[0] != stress_of(f)[0] or got == stress_of(f))
    da, dw = best["accepted"][0], best.get("wrong", (9,))[0]
    verdict = "accepted" if da <= TAU and da <= dw else "wrong_form" if dw <= TAU else "off_target"
    if verdict == "accepted" and ok_stress and not any(ok_stress): verdict = "wrong_stress"
    pick = best["wrong"] if verdict == "wrong_form" else best["accepted"]
    return dict(verdict=verdict, distance=round(da, 3), wrong_distance=None if dw == 9 else round(dw, 3),
                heard=hyp[pick[3]:pick[4]] if verdict != "off_target" else hyp[cost[1]:cost[2]], nearest=list(pick[1]),
                wrong_label=pick[2] if verdict == "wrong_form" else "", sentence_cost=round(cost[0], 2),
                span=[pick[3], pick[4]] if verdict != "off_target" else [cost[1], cost[2]])
