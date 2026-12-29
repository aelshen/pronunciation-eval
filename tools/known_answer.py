"""Known-answer test: make clips whose content we know, score them, and count the scorer's false alarms and misses.
taskpolicy -c utility env HF_HUB_OFFLINE=1 .venv/bin/python tools/known_answer.py"""
import itertools, json, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, soundfile as sf
from preval import ROOT, forced
from preval.bank import load, rows
from preval.phones import base, from_espeak, ipa, to_misaki, word_prons
from preval.recognize import SNAPS
from preval.score import THETA, WORST, judge

OUT, REPORTS = ROOT / "runs/known", ROOT / "reports"
AUDIO = OUT / "audio"
HOP = 0.02                       # seconds per recognizer frame, checked against every clip that gets edited
SEED, PER_CATEGORY, FADE = 20261228, 20, 0.005
PLANTED = dict(skipped="the word is left out", cut_short="the last 40% of the word is cut off",
               stutter="the first 120 ms of the word is said twice", pause="a 350 ms silence sits in the middle of the word")
LENGTHS = ["1-2", "3-4", "5-7", "8 or more"]

def read_json(p): return json.loads(p.read_text()) if p.exists() else {}
def length(n): return LENGTHS[0] if n <= 2 else LENGTHS[1] if n <= 4 else LENGTHS[2] if n <= 7 else LENGTHS[3]
def share(a, b): return f"{a} of {b} ({100 * a / b:.0f}%)" if b else "0 of 0"

def word_boundaries():
    """Numbers and abbreviations are written out as words in the source list, so their forms can be split back into words."""
    out = {}
    for _, (_w, acc, wrong, *_r) in rows("numbers.txt"):
        for s in f"{acc};{wrong}".split(";"):
            if not s.strip(): continue
            opts = []
            for w in s.split():
                seen = {}
                for p in word_prons(w): seen.setdefault(tuple(map(base, p)), p)
                opts.append(list(seen.values()))
            for c in itertools.islice(itertools.product(*opts), 24): out.setdefault(tuple(itertools.chain(*c)), c)
    return out

class Lab:
    """Caches for synthesis, recognition and audio. Models load only when something is missing."""
    def __init__(self):
        AUDIO.mkdir(parents=True, exist_ok=True)
        self.cache = read_json(OUT / "synth.json")
        self.em = dict(np.load(OUT / "emissions.npz")) if (OUT / "emissions.npz").exists() else {}
        self._tts = self._rec = None
        self.dirty, self.synths, self.synth_seconds = False, 0, 0.0
        snap = next(p for p in sorted(SNAPS.iterdir()) if (p / "config.json").exists() and (p / "vocab.json").exists())
        self.tokens = {i: t for t, i in json.load(open(snap / "vocab.json")).items()}
    def wav(self, cid): return AUDIO / f"{cid}.wav"
    def forget(self, cid): self.em.pop(cid, None); self.cache.pop(cid, None)
    def synth(self, cid, text):
        c = self.cache.get(cid)
        if c and c.get("text") == text and self.wav(cid).exists(): return c
        if self._tts is None:
            from preval.systems import Kokoro
            self._tts = Kokoro()
        self.forget(cid)
        t = time.time(); r = self._tts.synth(text, self.wav(cid)); self.synth_seconds += time.time() - t; self.synths += 1
        self.cache[cid] = dict(text=text, **r); self.dirty = True
        return self.cache[cid]
    def recognize(self, cid):
        c = self.cache[cid]
        if "phones" not in c or cid not in self.em:
            if self._rec is None:
                from preval.recognize import Recognizer
                self._rec = Recognizer()
            c["phones"] = self._rec.phones(self.wav(cid)); self.em[cid] = self._rec.emissions(self.wav(cid)); self.dirty = True
        return c["phones"], self.em[cid]
    def save(self):
        if not self.dirty: return
        np.savez_compressed(OUT / "emissions.npz", **self.em)   # first, so synth.json never gets ahead of it
        (OUT / "synth.json").write_text(json.dumps(self.cache, ensure_ascii=False))
        self.dirty = False

def score_clip(lab, it, cid, kind, form, fidelity):
    phones, E = lab.recognize(cid)
    rule = judge(from_espeak(phones), it)
    fit = forced.judge(E, lab.tokens, it, THETA, cap=WORST)
    return dict(clip=cid, item=it["id"], category=it["category"], kind=kind, form=list(form), fidelity=fidelity, verdict=fit["verdict"],
                fit=round(fit["accepted"], 3), fit_worst=round(fit["accepted_worst"], 3),
                fit_wrong=None if fit["wrong"] is None else round(fit["wrong"], 3), rule_verdict=rule["verdict"],
                **{"pass": fit["verdict"] == "accepted"}, sounds=len(form))

def target_span(lab, it, cid, x, sr):
    """Seconds where the target is: the fit scorer's frames, with any silence at either end trimmed off."""
    E = lab.em[cid]
    if abs(len(E) - len(x) / sr / HOP) > 2: raise ValueError(f"{cid}: {len(E)} frames for {len(x) / sr:.2f} s is not {HOP * 1000:.0f} ms a frame")
    f0, f1 = forced.score(E, lab.tokens, it, it["accepted"][0])["frames"]
    a, b = int(f0 * HOP * sr), min(len(x), int((f1 + 1) * HOP * sr))
    w = int(0.01 * sr)
    rms = lambda y: float(np.sqrt(np.mean(np.square(y, dtype=np.float64)))) if len(y) else 0.0
    floor = max(rms(x[i:i + w]) for i in range(0, len(x), w)) * 10 ** (-35 / 20)
    while b - a > w and rms(x[a:a + w]) < floor: a += w
    while b - a > w and rms(x[b - w:b]) < floor: b -= w
    return a, b

def join(parts, sr):
    """Concatenate, fading out and in around every cut."""
    out = [p.copy() for p in parts]
    for left, right in zip(out, out[1:]):
        n = min(int(FADE * sr), len(left)); m = min(int(FADE * sr), len(right))
        if n: left[-n:] *= np.linspace(1, 0, n)
        if m: right[:m] *= np.linspace(0, 1, m)
    return np.concatenate(out)

def edit(x, sr, a, b, kind):
    if kind == "skipped": return join([x[:a], x[b:]], sr)
    if kind == "cut_short": return join([x[:a + int(0.6 * (b - a))], x[b:]], sr)
    if kind == "stutter": return join([x[:a + min(int(0.12 * sr), b - a)], x[a:]], sr)
    mid = (a + b) // 2
    return join([x[:mid], np.zeros(int(0.35 * sr), x.dtype), x[mid:]], sr)

def main():
    start = time.time()
    lab, items, bounds = Lab(), load(), word_boundaries()
    by_id = {it["id"]: it for it in items}
    jobs = [(it, k, it[k if k == "accepted" else "wrong"][0]) for k in ("accepted", "wrong") for it in items if it[k]]
    results, skipped, plain_word = [], [], []

    print(f"{len(jobs)} forced clips", flush=True)
    for n, (it, kind, form) in enumerate(jobs, 1):
        cid = f"{it['id']}__{kind}"
        ps = " ".join(to_misaki(w) for w in bounds.get(tuple(form), [form]))
        made = lab.synth(cid, f"{it['prefix']}[{it['target']}](/{ps}/){it['suffix']}") if not lab.cache.get(cid, {}).get("plain") else lab.cache[cid]
        if ps not in made["chosen"] or made.get("plain") and not lab.wav(cid).exists():
            made = lab.synth(cid, f"{it['prefix']}[word](/{ps}/){it['suffix']}"); made["plain"] = True
        if ps not in made["chosen"]: skipped.append(cid); continue
        if made.get("plain"): plain_word.append(cid)
        results.append(score_clip(lab, it, cid, kind, form, True))
        if n % 50 == 0: lab.save(); print(f"  forced: {n}/{len(jobs)}, {lab.synths} synthesized, {time.time() - start:.0f}s", flush=True)
    lab.save()

    rng, chosen = random.Random(SEED), []
    for cat in dict.fromkeys(it["category"] for it in items):
        pool = sorted(r["clip"] for r in results if r["kind"] == "accepted" and r["category"] == cat and r["pass"] and r["fidelity"])
        chosen += rng.sample(pool, min(PER_CATEGORY, len(pool)))
    source = {r["clip"]: r for r in results}
    total, n = len(chosen) * len(PLANTED), 0
    print(f"{total} planted clips from {len(chosen)} passing clips", flush=True)
    for src in chosen:
        it = by_id[source[src]["item"]]
        x, sr = sf.read(lab.wav(src), dtype="float32")
        a, b = target_span(lab, it, src, x, sr)
        for kind in PLANTED:
            n += 1
            cid = f"{it['id']}__planted_{kind}"
            tag = f"{lab.cache[src]['text']}|{kind}|{a}|{b}"
            if not (lab.cache.get(cid, {}).get("text") == tag and lab.wav(cid).exists()):
                lab.forget(cid); sf.write(lab.wav(cid), edit(x, sr, a, b, kind), sr)
                lab.cache[cid] = dict(text=tag, source=src, span=[round(a / sr, 3), round(b / sr, 3)]); lab.dirty = True
            results.append(score_clip(lab, it, cid, f"planted_{kind}", it["accepted"][0], True))
            if n % 50 == 0: lab.save(); print(f"  planted: {n}/{total}, {time.time() - start:.0f}s", flush=True)
    lab.save()

    with open(OUT / "results.jsonl", "w") as f, open(OUT / "gold.jsonl", "w") as g:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            g.write(json.dumps(dict(clip=r["clip"], item=r["item"], kind=r["kind"], expected="fine" if r["kind"] == "accepted" else "wrong")) + "\n")
    # timing is kept across runs, since a cached re-run synthesizes nothing
    timing = read_json(OUT / "timing.json")
    if lab.synths > 100:
        timing = dict(clips=lab.synths, seconds_per_clip=round(lab.synth_seconds / lab.synths, 2)); (OUT / "timing.json").write_text(json.dumps(timing))
    report(results, by_id, skipped, plain_word, timing, len(jobs))
    print(f"synthesized this run: {lab.synths}; elapsed {time.time() - start:.0f}s")

def tally(rs):
    """Count, fit-scorer passes and rules-scorer passes."""
    return dict(clips=len(rs), fit_pass=sum(r["pass"] for r in rs), rules_pass=sum(r["rule_verdict"] == "accepted" for r in rs))

def table(head, lines):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, l)) + " |" for l in lines] + [""]

def report(results, by_id, skipped, plain_word, timing, asked):
    of = lambda kind: [r for r in results if r["kind"] == kind]
    acc, wrong = of("accepted"), of("wrong")
    planted = {k: of(f"planted_{k}") for k in PLANTED}
    n_planted = sum(map(len, planted.values()))
    cats = list(dict.fromkeys(r["category"] for r in results))
    sizes = [s for s in LENGTHS if any(length(r["sounds"]) == s for r in acc)]
    stress_only = lambda r: [base(p) for p in r["form"]] in [[base(p) for p in a] for a in by_id[r["item"]]["accepted"]]
    acc_by_cat = {c: tally([r for r in acc if r["category"] == c]) for c in cats}
    acc_by_len = {s: tally([r for r in acc if length(r["sounds"]) == s]) for s in sizes}
    wrong_by_cat = {c: tally([r for r in wrong if r["category"] == c]) for c in cats if any(r["category"] == c for r in wrong)}
    named = sum(r["verdict"] == "wrong_form" for r in wrong)
    so = [r for r in wrong if stress_only(r)]
    def only_s_z(r):
        """The wrong form is an accepted form with a single s turned into z, or z into s."""
        f = [base(p) for p in r["form"]]
        for a in by_id[r["item"]]["accepted"]:
            d = [{x, base(y)} for x, y in zip(f, a) if x != base(y)]
            if len(f) == len(a) and d == [{"S", "Z"}]: return True
        return False
    sz = [r for r in wrong if only_s_z(r)]
    rules_before = {r["item"] for r in acc if r["rule_verdict"] != "accepted"}
    planted_counts = {k: dict(clips=len(v), fit_fail=sum(not r["pass"] for r in v),
                              rules_fail=sum(r["rule_verdict"] != "accepted" for r in v),
                              rules_failed_unedited=sum(r["item"] in rules_before for r in v)) for k, v in planted.items()}
    data = dict(clips=dict(accepted=len(acc), wrong=len(wrong), planted=n_planted, skipped=skipped, plain_link_text=plain_word,
                           forced_asked=asked, exact_pronunciation=sum(r["fidelity"] for r in acc + wrong), synthesis=timing),
                accepted=dict(overall=tally(acc), by_category=acc_by_cat, by_sounds=acc_by_len, fit_failures=[r["clip"] for r in acc if not r["pass"]]),
                wrong=dict(overall=tally(wrong), by_category=wrong_by_cat, recognized_as_wrong_form=named,
                           stress_only=tally(so), s_z_only=tally(sz), fit_passes=[r["clip"] for r in wrong if r["pass"]]),
                planted=planted_counts, thresholds=dict(theta=THETA, worst=WORST))

    a, w = data["accepted"]["overall"], data["wrong"]["overall"]
    L = ["# Known-answer test", "",
         "We made clips with Kokoro where we chose the sounds ourselves, so we know what each clip should contain.",
         "Then we let the scorers judge them, to count false alarms and misses without anyone listening.",
         "We also damaged some good clips on purpose, to see which kinds of damage the scorers notice.", ""]
    L += table(["Kind of clip", "Made"], [["Accepted pronunciation", len(acc)], ["Known wrong pronunciation", len(wrong)],
                                         ["Damaged on purpose", n_planted]])
    L += [f"Skipped because the sounds could not be forced: {len(skipped)}" + (f" ({', '.join(skipped)})." if skipped else "."),
          f"Kokoro took the sounds exactly as given in {share(data['clips']['exact_pronunciation'], len(acc) + len(wrong))} of the clips we asked it to say.",
          f"The written word had to be swapped for a plain word to force the sounds in {len(plain_word)} clips."]
    if timing:
        sp = timing["seconds_per_clip"]
        L.append(f"Making a clip took {sp} seconds on average" + (", which is slow; the full set was still made." if sp > 3 else "."))
    L += ["", "## Accepted clips: should pass", "",
          f"Fit scorer: {share(a['fit_pass'], a['clips'])} pass. False alarms: {share(a['clips'] - a['fit_pass'], a['clips'])}.",
          f"Rules scorer: {share(a['rules_pass'], a['clips'])} pass. False alarms: {share(a['clips'] - a['rules_pass'], a['clips'])}.", ""]
    alarm = lambda t, key: share(t["clips"] - t[key], t["clips"])
    L += table(["Category", "Fit false alarms", "Rules false alarms"], [[c, alarm(t, "fit_pass"), alarm(t, "rules_pass")] for c, t in acc_by_cat.items()])
    L += table(["Sounds in the word", "Fit false alarms", "Rules false alarms"], [[s, alarm(t, "fit_pass"), alarm(t, "rules_pass")] for s, t in acc_by_len.items()])
    L += ["One warning: this is Kokoro's voice saying the sounds it was handed. A failure here can be the voice and not the scorer.", "",
          "Accepted clips the fit scorer fails. Higher scores are worse. A clip passes with an average of at most "
          f"{THETA} and a worst sound of at most {WORST}.", ""]
    L += table(["Item", "Target", "Sounds asked for", "Average", "Worst sound", "Verdict"],
               [[r["item"], by_id[r["item"]]["target"], ipa(r["form"]), r["fit"], r["fit_worst"], r["verdict"]] for r in acc if not r["pass"]])
    miss = lambda t, key: share(t[key], t["clips"])
    L += ["## Wrong clips: should fail", "",
          f"Fit scorer: fails {share(w['clips'] - w['fit_pass'], w['clips'])}. Misses: {miss(w, 'fit_pass')}.",
          f"Rules scorer: fails {share(w['clips'] - w['rules_pass'], w['clips'])}. Misses: {miss(w, 'rules_pass')}.",
          f"Of the fit scorer's failures, {share(named, w['clips'] - w['fit_pass'])} were recognized as the known wrong form.",
          f"Wrong forms that differ from an accepted form only in which syllable is stressed: {len(so)}. "
          f"The fit scorer passes {sum(r['pass'] for r in so)} of them and the rules scorer passes {data['wrong']['stress_only']['rules_pass']}.",
          f"Wrong forms that differ from an accepted form only by s against z: {len(sz)}. "
          f"The fit scorer passes {sum(r['pass'] for r in sz)} of them and the rules scorer passes {data['wrong']['s_z_only']['rules_pass']}.",
          "Where one of these passes, this test cannot say whether the voice blurred the sound or the recognizer did. Listen to those first.", ""]
    L += table(["Category", "Fit misses", "Rules misses"], [[c, miss(t, "fit_pass"), miss(t, "rules_pass")] for c, t in wrong_by_cat.items()])
    L += ["Wrong clips the fit scorer passes:", ""]
    L += table(["Item", "Target", "Wrong sounds asked for", "Average", "Worst sound", "Only stress differs"],
               [[r["item"], by_id[r["item"]]["target"], ipa(r["form"]), r["fit"], r["fit_worst"], "yes" if stress_only(r) else "no"] for r in wrong if r["pass"]])
    L += ["## Damage planted on purpose", "",
          "Each started as an accepted clip that the fit scorer passed, so a fit failure here comes from the damage.",
          "The rules scorer already failed some of those clips before the damage. That count is in the last column.",
          "Where the word starts and ends is estimated, so a cut can clip a little of the next word too.", ""]
    L += table(["Damage", "Fit fails", "Rules fails", "Rules failed it undamaged"],
               [[PLANTED[k], share(t["fit_fail"], t["clips"]), share(t["rules_fail"], t["clips"]), t["rules_failed_unedited"]] for k, t in planted_counts.items()])
    for k, t in planted_counts.items():
        f = t["fit_fail"] / max(1, t["clips"])
        verdict = ("sees this most of the time" if f >= 0.8 else "sees this only some of the time" if f >= 0.5
                   else "misses this more often than not" if f >= 0.2 else "cannot see this")
        L.append(f"- When {PLANTED[k]}, the fit scorer {verdict}: it fails {t['fit_fail']} of {t['clips']}.")
    L += ["", "## Where a person is still needed", "",
          "Listed here: any damage the fit scorer catches less than 80% of the time, and any group where it raises a false alarm",
          "on 10% or more of good clips or misses 20% or more of wrong ones.", ""]
    need = [f"- Clips where {PLANTED[k]}: the fit scorer lets {share(t['clips'] - t['fit_fail'], t['clips'])} through."
            for k, t in planted_counts.items() if t["fit_fail"] < 0.8 * t["clips"]]
    for label, groups in (("Category", acc_by_cat), ("Words with this many sounds:", acc_by_len)):
        need += [f"- {label} {g}: false alarms on {alarm(t, 'fit_pass')} of good clips." for g, t in groups.items() if t["clips"] - t["fit_pass"] >= 0.1 * t["clips"]]
    need += [f"- Category {g}: misses {miss(t, 'fit_pass')} of wrong clips." for g, t in wrong_by_cat.items() if t["fit_pass"] >= 0.2 * t["clips"]]
    if so and sum(r["pass"] for r in so) >= 0.2 * len(so):
        need.append(f"- Stress: the fit scorer passes {share(sum(r['pass'] for r in so), len(so))} of the wrong clips where only the stress differs.")
    if sz and sum(r["pass"] for r in sz) >= 0.2 * len(sz):
        need.append(f"- Words where only s against z decides it: the fit scorer passes {share(sum(r['pass'] for r in sz), len(sz))} of the wrong clips.")
    L += need or ["- Nothing crossed those lines."]
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "known_answer.md").write_text("\n".join(L) + "\n")
    (REPORTS / "known_answer.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))

    print(f"clips: {len(acc)} accepted, {len(wrong)} wrong, {n_planted} planted, {len(skipped)} skipped")
    print(f"accepted false alarms: fit {alarm(a, 'fit_pass')}, rules {alarm(a, 'rules_pass')}")
    print(f"wrong misses: fit {miss(w, 'fit_pass')}, rules {miss(w, 'rules_pass')}")
    print("planted caught by fit: " + ", ".join(f"{k} {t['fit_fail']}/{t['clips']}" for k, t in planted_counts.items()))
    print("planted failed by rules: " + ", ".join(f"{k} {t['rules_fail']}/{t['clips']}" for k, t in planted_counts.items()))

if __name__ == "__main__": main()
