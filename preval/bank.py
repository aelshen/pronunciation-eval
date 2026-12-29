"""Build data/items.jsonl from the source lists in data/src, attach attributes, and check the bank for problems."""
import json, re
from pathlib import Path
from wordfreq import zipf_frequency
from . import ROOT
from .phones import VOWELS, base, check, distance, in_cmudict, parse, phrase_prons, words

SRC = ROOT / "data/src"
SCENARIO = {"homograph": "Words whose sound depends on meaning", "number": "Numbers, dates and abbreviations", "name": "People's names",
            "place": "Place names", "drug": "Drug names", "borrowed": "Borrowed words"}
NAME_T = {"1": "Call [X].", "2": "Send a text to [X].", "3": "Your next meeting is with [X].", "4": "[X] is calling.",
          "5": "Share my arrival time with [X].", "6": "Call Doctor [X]."}
DRUG_T = ["It is time to take your [X].", "Your [X] prescription is ready.", "Remind me to take [X] tonight.", "Add [X] to the pharmacy order."]

STATES = dict(AK="Alaska", AR="Arkansas", AZ="Arizona", CA="California", CT="Connecticut", DE="Delaware", FL="Florida", HI="Hawaii", IA="Iowa", ID="Idaho",
              IL="Illinois", KY="Kentucky", LA="Louisiana", MA="Massachusetts", ME="Maine", MI="Michigan", MT="Montana", NC="North Carolina", NH="New Hampshire",
              NJ="New Jersey", NV="Nevada", NY="New York", OH="Ohio", OR="Oregon", PA="Pennsylvania", SC="South Carolina", SD="South Dakota", TX="Texas",
              VA="Virginia", WA="Washington")

def rows(name, folder=SRC):
    for n, line in enumerate((Path(folder) / name).read_text().splitlines(), 1):
        if line.strip() and not line.startswith("#"):
            yield n, [f.strip() for f in line.split("|")]

def prons(field): return [check(parse(p)) for p in field.split(";") if p.strip()]
def spoken(field): return [p for s in field.split(";") if s.strip() for p in phrase_prons(s.split())]
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def band(z): return "very common" if z >= 5 else "common" if z >= 4 else "uncommon" if z >= 3 else "rare" if z > 0 else "not in the word list"

def item(cat, key, sentence, accepted, wrong, attrs, lemma, wrong_labels=None, n=None):
    m = re.match(r"^(.*)\[(.+?)\](.*)$", sentence)
    if not m: raise ValueError(f"no [target] in: {sentence}")
    pre, target, suf = m.groups()
    z = max(zipf_frequency(w, "en") for w in re.findall(r"[A-Za-zñ']+", target)) if re.search("[A-Za-z]", target) else 0.0
    syl = sum(base(p) in VOWELS for p in accepted[0])
    attrs = dict(attrs, **{"word frequency": band(z), "syllables": "1" if syl == 1 else "2" if syl == 2 else "3" if syl == 3 else "4 or more",
                           "in CMUdict": "yes" if all(in_cmudict(w) for w in words(target)) else "no"})
    return dict(id=f"{cat}-{slug(key)}", category=cat, scenario=SCENARIO[cat], text=pre + target + suf, target=target, prefix=pre, suffix=suf,
                accepted=[list(p) for p in accepted], wrong=[list(p) for p in wrong], wrong_labels=wrong_labels or [], attrs=attrs, lemma=lemma.lower(),
                evidence="draft", zipf=round(z, 2))

def build(folder=SRC, out=ROOT / "data/items.jsonl"):
    items, seen = [], {}
    def add(it):
        k = it["id"]; seen[k] = seen.get(k, 0) + 1
        if seen[k] > 1: it["id"] = f"{k}-{seen[k]}"
        items.append(it)
    hom = list(rows("homographs.txt", folder)); senses = {}
    for _, (w, sense, pos, pr, *_r) in hom: senses.setdefault(w.lower(), {})[sense] = prons(pr)
    for _, (w, sense, pos, pr, dom, diff, cue, cpos, sent) in hom:
        other = [(p, s) for s, ps in senses[w.lower()].items() if s != sense for p in ps]
        add(item("homograph", f"{w}-{sense}", sent, prons(pr), [p for p, _ in other],
                 {"part of speech": pos, "how common the reading is": dom, "what differs": diff, "what settles it": cue, "where the cue is": cpos},
                 w, [f"the “{s}” reading" for _, s in other]))
    for _, (wr, acc, wrong, typ, amb, sent) in rows("numbers.txt", folder):
        add(item("number", f"{typ}-{wr}", sent, spoken(acc), spoken(wrong), {"type": typ, "ambiguous out of context": amb}, wr,
                 [f"read as “{s.strip()}”" for s in wrong.split(";") if s.strip() for _ in phrase_prons(s.split())]))
    for _, (nm, acc, wrong, kind, src, t) in rows("names.txt", folder):
        add(item("name", nm, NAME_T[t].replace("[X]", f"[{nm}]"), prons(acc), prons(wrong), {"kind": kind, "source language": src}, nm,
                 ["a spelling-based guess"] * len(prons(wrong))))
    for _, (pl, acc, wrong, state, src, kind, sent) in rows("places.txt", folder):
        it = item("place", f"{pl}-{state}", sent, prons(acc), prons(wrong), {"kind": kind, "source language": src, "state": state}, pl,
                  ["a spelling-based or out-of-town form"] * len(prons(wrong)))
        tail = re.match(r"\s+((?:[A-Z][a-z]+ ?)+)", it["suffix"])   # "Expressway", "Street", "National Park"
        it["said_in"] = STATES[state]; it["map_query"] = f"{pl}{' ' + tail.group(1).strip() if tail else ''}, {STATES[state]}"
        add(it)
    drugs = list(rows("drugs.txt", folder)); dp = {d.lower(): prons(a) for _, (d, a, *_r) in drugs}
    for i, (_, (d, acc, kind, fam, twin)) in enumerate(drugs):
        tw = dp.get(twin.lower(), []) if twin != "-" else []
        add(item("drug", d, DRUG_T[i % 4].replace("[X]", f"[{d}]"), prons(acc), tw, {"generic or brand": kind, "suffix family": fam,
                 "has a sound-alike twin": "yes" if tw else "no"}, d, [f"the sound-alike drug {twin}"] * len(tw)))
    for _, (w, acc, wrong, src, est, dom, sent) in rows("borrowed.txt", folder):
        add(item("borrowed", w, sent, prons(acc), prons(wrong), {"source language": src, "established in US English": est, "domain": dom}, w,
                 ["a spelling-based guess"] * len(prons(wrong))))
    problems = []
    for it in items:
        for side in ("prefix", "suffix"):
            try: it[side + "_phones"] = [list(p) for p in phrase_prons(words(it[side]), cap=1)][0] if words(it[side]) else []
            except KeyError as e: problems.append(f"{it['id']}: carrier word not in the dictionary: {e}"); it[side + "_phones"] = []
        for w, lab in zip(it["wrong"], it["wrong_labels"] + [""] * 99):
            for a in it["accepted"]:
                if distance(a, [base(p) for p in w]) * len(a) < 1:      # less than one whole phone apart under the variation rules
                    problems.append(f"{it['id']}: wrong form {' '.join(w)} cannot be told apart from accepted {' '.join(a)}")
    Path(out).parent.mkdir(exist_ok=True)
    with open(out, "w") as f:
        for it in items: f.write(json.dumps(it, ensure_ascii=False) + "\n")
    return items, problems

def load():
    with (ROOT / "data/items.jsonl").open() as stream:
        return [json.loads(line) for line in stream]
