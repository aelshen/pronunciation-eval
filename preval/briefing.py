"""Portable customer report. Audio, measurements and masked import keys live in one file."""
import base64
import json
from pathlib import Path

from . import ROOT, bank, dataset, webguides
from .evidence import ALWAYS, NAMES, REQUIRED, SEVERITIES
from .io import digest, read_lines, write
from .library import CATEGORIES, label


def recording(entry):
    path = ROOT / entry["path"]
    if digest(path) != entry["sha256"]:
        raise ValueError("Demonstration recording differs from measured recording")
    return "data:audio/wav;base64," + base64.b64encode(path.read_bytes()).decode()


# Examples are intentionally disclosed and reserved from the human pilot.
CASES = {
    "homograph-resume-job-summary-2": ("Context · resume as a noun", "The attachment is a job summary. A valid verb reading could fail contextual choice while still passing sound accuracy."),
    "homograph-resume-continue": ("Context · resume as a verb", "The assistant is asking about continuing navigation. Compare the reading with the job summary."),
    "name-zhang": ("Name · Zhang", "There is no recording of this person's preference. Accept plausible variants and flag gaps in the guide."),
    "place-houston-ny": ("Place · Houston Street", "The destination is in Manhattan. Use the local street reading."),
    "place-houston-tx": ("Place · Houston, Texas", "The destination is the city in Texas. Compare this with the New York street."),
    "drug-hydralazine": ("Medication · hydralazine", "The notification names one medication. A pharmacy reviewer should verify the identity before any conclusion about confusion."),
    "borrowed-bruschetta": ("Borrowed word · bruschetta", "Consider established US and source-language readings. The guide is provisional."),
    "number-road-number-i-95": ("Road number · I-95", "Check the complete route and direction, including the final qualifier."),
}


def listening_cases(turns,systems):
    groups = {(t["system"],t["item"]):t for t in turns.values() if t["reserved"] and not t["pilot"]}
    result = []
    for item,(title,hint) in CASES.items():
        clips, script = [], None
        for model in systems:
            r = groups.get((model,item))
            if r is None:
                continue
            script = r["transcript"]
            wav = recording(dict(path=f"runs/{model}/audio/{item}.wav",sha256=r["sha256"]))
            clips.append(dict(voice=label(model), audio=wav, word=r["word_check"]["passed"],
                              distance=r["phones"].get("edits_per_reference_phone"),
                              edits=r["phones"].get("edits"), sounds=r["phones"].get("reference_phones"),
                              ipa=r["phones"].get("estimated_ipa")))
        if clips:
            result.append(dict(title=title,script=script,
                               hint=hint,clips=clips))
    return result


def simulation_note(directory):
    """Describe the separate exercise only when its measured exports and key are available."""
    key, source = directory/"key.json",directory/"simulated.json"
    if not key.exists() or not source.exists():
        return ""
    control = json.loads(key.read_text())
    rows = json.loads(source.read_text())
    if any(r["source"]!="simulation" or r["version"]!=control["version"] for r in rows):
        return ""
    edited = [r["turn"] for r in control["tasks"] if r["edit_seconds"] and not r["repeat_of"]]
    repeats = [(r["turn"],r["repeat_of"]) for r in control["tasks"] if r["repeat_of"]]
    def select(name):
        return {r["turn"]:r for r in rows if r["rater"]==name}
    yes, chart = select("Always approve"),select("Waveform only")
    turns = {r["turn"] for r in control["tasks"]}
    if (not edited or not repeats or set(yes)!=turns or set(chart)!=turns or
            any(r["played_fraction"] for r in chart.values())):
        return ""
    same = sum(yes[a]["dropout"]==yes[b]["dropout"] for a,b in repeats)
    misses = sum(yes[k]["dropout"]=="No" for k in edited)
    hits = sum(chart[k]["dropout"]=="Yes" for k in edited)
    return ('<div class="rail"><h3>Reviewer checks · Separate simulation</h3><p>'
            f'An agent that approved every reply agreed with itself on {same}/{len(repeats)} repeats '
            f'and missed {misses}/{len(edited)} dropouts. Another found {hits}/{len(edited)} using the '
            'waveform with zero playback. Neither session contributes a human rating.</p></div>')


def report(data, turns, chosen, pairs, folder, methods):
    # Replay only the exact recordings reviewed. Names and excerpts come from the
    # benchmark script, never from a reviewer's code, comments or local file paths.
    tasks = {}
    items = {r["id"]:r for r in bank.load()}
    for i,uid in enumerate(chosen,1):
        t = turns[uid]
        word = t["word_check"]
        path = (folder / data["pilot_dir"] / "audio" / (uid+".wav")).resolve()
        tasks[uid] = dict(number=i, script=t["transcript"], system=t["system"],
                          kind=items[t["item"]]["attrs"].get("type"),
                          duration=t["timing"]["duration_ms"], category=t["category"],
                          target=word["target"], screened=word["passed"], competition=word["rival"] is not None,
                          audio=recording(dict(path=path,sha256=t["sha256"])),
                          edits=t["phones"].get("edits"), sounds=t["phones"].get("reference_phones"))
    case = next((r for r in pairs if r["item"]=="number-abbreviation-blvd"), None)
    demo = None
    if case:
        demo = dict(script=case["text"])
        for key in ("retained","removed"):
            arm = case["arms"]["expanded_"+key]
            demo[key] = dict(ms=arm["gap_ms"], audio=recording(arm))
    learning = {}
    for model in data["learning"]:
        comparisons = read_lines(ROOT/"runs/reading-study"/model/"comparisons.jsonl")
        for kind in ("fraction","date"):
            example = next((r for r in comparisons if r["id"]=="number-study-5-8-"+kind), None)
            if example is None:
                continue
            group = learning.setdefault(model,{})
            group[kind] = {}
            for arm in ("raw","trained"):
                record = example["arms"][arm]
                group[kind][arm] = dict(text=record["text"], passed=record["passed"],
                    audio=recording(dict(path=record["audio"],sha256=record["sha"])))
    sample = dataset.report_sample()
    sample["audio"] = {path: recording(dict(path=dataset.COLLECTION/path, sha256=sha))
                       for path,sha in {r["audio_path"]:r["audio"]["sha256"] for r in sample["candidates"]}.items()}
    report_data = dict(version=data["version"], categories=CATEGORIES, names=NAMES, required=REQUIRED,
                       dataset=sample,
                       always=ALWAYS, severity=SEVERITIES, tasks=tasks, example=demo,
                       learning_audio=learning, cases=listening_cases(turns,data["systems"]), data=data)
    key_path=ROOT/"reports/qa/key.json"
    if key_path.is_file():
        key=json.loads(key_path.read_text())
        report_data["calibration"]=dict(version=key["version"],tasks=[
            {k:t[k] for k in ("turn","script","repeat_of","edit_seconds")} for t in key["tasks"]])
    template = (ROOT/"preval/briefing.html").read_text()
    guides, private = webguides.build(folder, methods, data)
    template = template.replace("<!--WEB-GUIDES-->", guides)
    template = template.replace("<!--PRESENTER-->", '<a id="toNotes" href="#notes">Presenter notes</a>' if private else "")
    template = template.replace("<!--SAMPLE-VIEW-->",(ROOT/"preval/sample_view.js").read_text())
    template = template.replace("<!--REVIEW-INSIGHTS-->",(ROOT/"preval/review_insights.js").read_text())
    template = template.replace("<!--REVIEW-IMPORT-->",(ROOT/"preval/review_import.js").read_text())
    template = template.replace("<!--QA-METRICS-->",(ROOT/"qa/metrics.js").read_text())
    template = template.replace("<!--AGREEMENT-->",(ROOT/"qa/agreement.js").read_text())
    if (folder.parent/"qa/report.html").is_file():
        template = template.replace("<!--QA-NOTE-->",simulation_note(folder.parent/"qa"))
        template = template.replace("<!--CALIBRATION-->",'<p class="noPrint calibration"><a href="../qa/report.html" '
            'target="_blank" rel="noopener">See the separate reviewer QA simulation ↗</a></p>')
    blob = json.dumps(report_data, ensure_ascii=False, allow_nan=False, separators=(",",":"))
    write(folder/"report.html", template.replace("<!--EVIDENCE-->", blob.replace("<",r"\u003c")))


def findings(data):
    metrics = data["diagnostics"]["systems"]
    lines = ["## Where to investigate", "",
             "Check medication identities and time-sensitive directions first. Use a qualified reviewer to distinguish an "
             "unfamiliar but valid pronunciation from a different drug, destination or instruction. "
             "A flag by itself establishes neither a mix-up nor its consequence.", "",
             "The table counts **target-word flags** on the same scripts for each system. "
             "The separate whole-reply checks below include every spoken word and the timing between them.", "",
             "| Challenge | " + " | ".join(s["name"] for s in metrics.values()) + " |",
             "|---|"+"---:|"*len(metrics)]
    for k,name in CATEGORIES.items():
        rows=[s["categories"][k] for s in metrics.values()]
        lines.append("| "+name+" | "+" | ".join(f"{r['flags']}/{r['n']}" for r in rows)+" |")
    lines += ["| **All scripts** | "+" | ".join(f"**{s['flags']}/{s['total']}**" for s in metrics.values())+" |", "",
              "The word check compares the fit of a draft pronunciation with the recognizer’s best path. "
              "It flags a mean penalty above 0.85, an individual sound penalty above 5, or a better fitting listed rival. "
              "These settings were selected on Kokoro controls. A flag can reflect a bad key or a recognizer error. "
              "This challenge set cannot establish a model ranking for drivers.", ""]
    for pair in data["diagnostics"]["pairs"]:
        a,b = label(pair["left"]),label(pair["right"])
        w=pair["word"]
        if w["interval"]:
            lines += [f"On identical scripts, {w['gains']} passed the word check only for {b} and "
                      f"{w['losses']} only for {a}. The paired change in passes from {a} to {b} was "
                      f"{w['delta']*100:+.1f} percentage points (95% interval {100*w['interval'][0]:+.1f} to "
                      f"{100*w['interval'][1]:+.1f}, resampling {w['clusters']} written forms together). "
                      "The interval covers the mix of scripts. It excludes voice and reference uncertainty.", ""]
        drug = pair["drug"]
        if drug["n"]:
            lines += [f"**Medication review.** The two screens flagged {drug['both']} of the same names, "
                      f"with {drug['left_only']} more for {a} alone and {drug['right_only']} for {b} alone. "
                      f"Only {drug['with_rival']}/{drug['n']} scripts include an explicit alternative pronunciation to test. "
                      "Ask a pharmacy reviewer to confirm identities and alternatives, including a sample that passed both. "
                      "Use local speakers to verify time-sensitive directions.", ""]
        if pair["matched"]:
            lines += [f"On {pair['matched']} scripts with complete full-reply estimates for both voices, "
                      f"the median edits per reference sound were {pair['left_median']:.3f} for {a} and "
                      f"{pair['right_median']:.3f} for {b}. Lower values mean a closer match to the supplied script.", ""]
    return lines


def human_table(data, turns):
    if not data["reviewers"]:
        return []
    lines = ["| Reviewer | Reviewed | Graded / reviewed | Passed / graded | Unresolved | Safety review |",
             "|---|---:|---:|---:|---:|---:|"]
    for r in data["reviewers"]:
        c = r["counts"]
        fraction = f"{c.get('Pass',0)}/{r['graded']}" if r["graded"] else "—"
        lines.append(f"| {r['reviewer']} | {r['reviewed']} | {r['graded']}/{r['reviewed']} | {fraction} | "
                     f"{c.get('Unresolved',0)} | {c['safety_review']} |")
    lines += ["", "Each row is one reviewer’s independent judgment. Unrated and unresolved turns never count as passes. "
              "See the interactive report for criterion counts and evidence outside the word screen.", ""]
    for r in data["reviewers"]:
        rows = r["observations"]
        pronunciation = [x for x in rows if any(x["answers"][key]=="No" for key in ("1.1","1.2","1.3"))]
        clear = sum(x["answers"]["2.1"]=="Yes" for x in rows)
        easy = sum(x["answers"]["2.2"]=="Low" for x in pronunciation)
        failed = [x for x in rows if x["decision"]=="Fail"]
        unknown = sum(x["impact"]=="unspecified" for x in failed)
        lines += [f"### Reviewer {r['reviewer']} · What a limited review would catch", "",
                  f"The reviewer could make out all the words in {clear}/{len(rows)} replies and marked a "
                  f"pronunciation concern in {len(pronunciation)}. Listening effort was low in {easy} of those. "
                  f"Severity was unspecified on {unknown} failed replies.", "",
                  "| Which replies go to a listener? | Replies sent | Failed replies included |",
                  "|---|---:|---:|"]
        for label,rule in (("Word flags",lambda t:not t["word_check"]["passed"]),
                           ("Word flags + every medicine",lambda t:not t["word_check"]["passed"] or t["category"]=="drug"),
                           ("Every reply",lambda t:True)):
            sent = [x for x in rows if rule(turns[x["turn"]])]
            caught = sum(x["decision"]=="Fail" for x in sent)
            value = f"{caught}/{len(failed)}" if failed else "—"
            lines.append(f"| {label} | {len(sent)}/{len(rows)} | {value} |")
        lines += ["", "Each listener graded the entire reply. The automatic check tests one word or phrase. "
                  "The comparison replays possible review rules on these same replies. Validate on a fresh sample.", ""]
        for decision, passed, message in (("Fail",True,"passed the word check but raised a reviewer concern"),
                                          ("Pass",False,"drew a word flag but passed human review"),
                                          ("Unresolved",None,"remained unresolved")):
            items = [turns[x["turn"]]["word_check"] for x in rows if x["decision"]==decision]
            labels = [w["target"] for w in items if passed is None or w["passed"]==passed]
            if labels:
                subject="The reply" if len(labels)==1 else "The replies"
                lines.append(f"- {subject} containing " + ", ".join(f"“{v}”" for v in labels) + f" {message}.")
        lines.append("")
    for pair in data["agreement"]:
        lines += [f"### Reviewers {pair['a']} and {pair['b']}", "",
                  "| Check | Shared | Same / binary | Both No | Cohen’s κ |",
                  "|---|---:|---:|---:|---:|"]
        for check, counts in pair["checks"].items():
            equal = f"{counts['equal']}/{counts['n']}" if counts["n"] else "—"
            kappa = f"{counts['kappa']:.2f}" if counts["kappa"] is not None else "—"
            lines.append(f"| {check} {NAMES[check]} | {counts['overlap']} | {equal} | {counts['nn']} | {kappa} |")
        lines += ["", "Binary agreement uses only shared Yes/No answers. A dash indicates insufficient comparable "
                  "replies or an undefined estimate. Shared errors can produce high agreement.", ""]
    return lines


def training_section(data):
    if not data["learning"]:
        return []
    lines = ["## Can a model learn which number reading fits?", "",
             "A text reader is a small program that rewrites numbers before the speech model sees a sentence. "
             "It learns from labeled sentences when 5/8 should mean “May eighth” or “five eighths” and when five digits "
             "represent a code or a quantity. Fixed English rules write out the selected reading. The voice stays fixed. "
             "The primary outcome requires the number to pass in **both** contexts for each held-out value.", ""]
    for model,d in data["learning"].items():
        sizes = d["sizes"]
        lines += [f"### {label(model)}", "",
                  f"{sizes['train']} training replies, {sizes['dev']} development replies and {sizes['challenge']} challenge replies. "
                  "No shared written values or sentence frames.", "",
                  "| Input | Both readings passed | Word checks passed | Mean full-reply edits per sound |",
                  "|---|---:|---:|---:|"]
        for key,title in [("raw","Original text"),("fixed","Always date or code"),("shuffled","Shuffled labels"),("trained","Trained on context")]:
            arm=d["challenge"][key]
            p,w=arm["pairs"],arm["words"]
            distance=arm["mean_edit_rate"]
            lines.append(f"| {title} | {p['after']}/{p['n']} | {w['after']}/{w['n']} | {distance if distance is not None else '—'} |")
        t=d["challenge"]["trained"]
        b=d["bank"]
        lines += ["", f"The reader chose the intended written words in {t['exact']}/{sizes['challenge']} sentences. "
                  f"The audio then passed {t['words']['after']}/{t['words']['n']} word checks. "
                  f"Full-reply distances use {t['full_reply_n']} comparable replies. On the original bank, the "
                  f"reader changed {b['changed']} inputs. The word check gained {b['gains']} and lost {b['losses']} passes. "
                  "That comparison is exploratory.", ""]
    lines += ["Training changed the text reader. The voice weights stayed fixed. The test measures a narrow intervention "
              "on authored scripts with familiar cues. Confirm listener benefit on new recordings before expanding it.", ""]
    return lines
