"""Full-turn evidence and human verdicts. Never promote a word screen to a listener vote."""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
from statistics import median

from . import ROOT
from .gaps import measure, CUTOFF_DB, FRAME_MS, REVIEW_MS
from .io import as_json, as_lines, digest, fingerprint, read_lines, write
from .library import CATEGORIES, Library, label
from .reference import reference
from .score import THETA, WORST
from .turn_pilot import annotation_packet
from .turn_example import comparison
from . import turn_signals, evidence, briefing

from .evidence import REQUIRED, SEVERITIES


def rubric_version():
    paths = sorted((ROOT / "rubric").glob("[0-9].*-*.md"))
    ids = [p.name.split("-")[0] for p in paths]
    if set(ids) != set(REQUIRED) | {"2.2"} or len(ids) != len(set(ids)):
        raise ValueError("Update the check assignments to match the full-turn rubric.")
    return "turn-" + fingerprint({p.name:digest(p) for p in paths + [ROOT / "FRAMEWORK.md"]})[:16]


def check(value, why):
    if not value:
        raise ValueError(why)


def import_annotations(path, turns, version):
    """Load one reviewer record per reply. Preserve evidence without assigning consensus."""
    by_turn = defaultdict(list)
    seen = set()
    for number, row in enumerate(read_lines(path),1):
        try:
            uid=row["turn"]
            check(row.get("mode")=="transcript_visible_unlimited_replay" and row.get("source")=="human",
                  "Expected an export from the full-reply annotation page")
            check(row.get("version")==version and uid in turns and not turns[uid]["reserved"],"Unknown or stale reply")
            turn=turns[uid]
            check(row["transcript"]==turn["transcript"],"Script differs from the reviewed turn")
            code=row["rater"].strip().casefold()
            check(code and (uid,code) not in seen,"Missing reviewer code or duplicate submission")
            seen.add((uid,code))
            check(all(isinstance(row.get(k,""),str) for k in ("guide_issue","other","safety_concern")),
                  "Review notes must be text")
            check(isinstance(row["spans"],list) and isinstance(row["ratings"],list),"Invalid spans or ratings")
            spans={}
            for span in row["spans"]:
                a,b=span["start_seconds"],span["end_seconds"]
                check(type(span["id"]) is int and span["id"]>0 and span["id"] not in spans
                      and all(type(x) in (int,float) for x in (a,b)) and 0<=a<b<=turn["timing"]["duration_ms"]/1000+.001,
                      "Duplicate span or timestamp outside the recording")
                spans[span["id"]]=[a,b]
            ids=[r["id"] for r in row["ratings"]]
            check(len(ids)==len(set(ids)) and set(ids)==set(REQUIRED)|{"2.2"}, "Incomplete rating set")
            words=row["transcript"].split()
            for rating in row["ratings"]:
                allowed=("Low","Moderate","High") if rating["id"]=="2.2" else ("Yes","No","Can’t tell","Does not apply")
                check(rating["answer"] in allowed, "Unrecognized response")
                problems=rating.get("problems",[])
                check(isinstance(problems,list) and bool(problems)==(rating["answer"]=="No"), "Problems must correspond to a No")
                for issue in problems:
                    check(issue["impact"] in (*SEVERITIES,None), "Unrecognized impact")
                    check([spans[k] for k in issue["span_ids"]]==issue["spans_seconds"],"Span changed or missing")
                    for word in issue["words"]:
                        check(type(word["index"]) is int and 0<=word["index"]<len(words) and words[word["index"]]==word["text"],"Word differs from script")
            by_turn[uid].append(row)
        except (KeyError,TypeError,ValueError,AttributeError,IndexError) as exc:
            raise ValueError(f"{path}, record {number}: {exc}") from exc
    return by_turn


def reservations(lib):
    """Reserve all readings of practice words, earlier examples and already reviewed words."""
    ids = set()
    for path in (ROOT/"rubric").glob("[0-9].*-*.md"):
        ids.update(re.findall(r"/known/audio/([a-z0-9-]+)__", path.read_text()))
    fixed = set(json.loads((ROOT/"data/reserved.json").read_text()))
    return fixed | {lib.items[i]["lemma"] for i in ids if i in lib.items}


def audit(lib, system, rows):
    folder = ROOT / "runs" / system
    m = json.loads((folder / "manifest.json").read_text())
    check(m["system"]==system and not m["preview"] and m["items"]==len(rows) and m["bank"]==lib.bank_id,
          "Stale or partial run "+system)
    check(digest(folder/"results.jsonl")==m["output"], "Changed result file for "+system)
    check((m["mean_limit"],m["worst_limit"])==(THETA,WORST), "Different cutoffs for "+system)
    for r in rows:
        a,b,c = [r["checks"][k] for k in ("M1","M2","M3")]
        check(type(a) is bool and type(b) is bool and (c is None or type(c) is bool) and
              r["pass"] is (a and b and c is not False), "Invalid machine checks for "+r["id"])
    return m


def collect(lib, systems, version, reserved):
    turns, manifests = {}, {}
    for system in systems:
        rows = lib.runs[system]
        manifests[system] = audit(lib,system,rows)
        cache = ROOT/"runs"/system/"synth.json"
        estimates = json.loads(cache.read_text()) if cache.exists() else {}
        for r in rows:
            item = lib.items[r["id"]]
            wav = lib.paths[lib.keys[system,r["id"]]]
            check(wav.is_file(), "Restore missing audio "+str(wav))
            context = {"region":item["said_in"]} if item.get("said_in") else {}
            uid = fingerprint([version,system,r["item_sha256"],r["clip_sha256"],context])[:24]
            turns[uid] = dict(system=system,item=r["id"],group=item["lemma"],category=item["category"],
                              context=context, sha256=r["clip_sha256"], transcript=item["text"],
                              timing=turn_signals.timing(wav),
                              word_check=dict(target=item["target"],passed=r["pass"],checks=r["checks"],
                                              result=r["audio"]["verdict"],mean=r["audio"]["fit"],
                                              peak=r["audio"]["fit_worst"],rival=r["audio"]["fit_wrong"]),
                              phones=turn_signals.phone_comparison(item,estimates.get(r["id"]),r["clip_sha256"]),
                              reserved=item["lemma"] in reserved)
    check(len({m["recognizer"] for m in manifests.values()})==1, "Use the same recognizer across voices")
    return turns,manifests


def pilot(turns):
    """Balance categories and voices without looking at audio, model checks or reviewer answers."""
    chosen, groups, counts = [], set(), Counter()
    def rank(seed, uid):
        r=turns[uid]
        return fingerprint([seed, r["system"], r.get("item",uid)])
    for cat in CATEGORIES:
        for _ in range(2):
            possible = [u for u,r in turns.items() if r["category"]==cat and not r["reserved"]
                        and r["group"] not in groups]
            if possible:
                uid = min(possible,key=lambda u:(counts[turns[u]["system"]],rank("pilot",u)))
                chosen.append(uid)
                counts[turns[uid]["system"]] += 1
                groups.add(turns[uid]["group"])
    return sorted(chosen, key=lambda u:rank("order",u))


def packets(lib, turns, chosen, folder, version):
    tasks = []
    for uid in chosen:
        r = turns[uid]
        clip = lib.paths[lib.keys[r["system"],r["item"]]]
        audio = "audio/"+uid+".wav"
        write(folder/audio,clip.read_bytes())
        ref = reference(lib.items[r["item"]])
        tasks.append(dict(turn=uid,version=version,audio=audio,context=r["context"],reference=ref))
    write(folder/"tasks.jsonl",as_lines(tasks))
    write(folder.parent/"annotation.html",annotation_packet(tasks,folder))


def measurements(rows):
    annotations=[a for r in rows for a in r["annotations"]]
    reserved=sum(r["reserved"] for r in rows)
    return dict(total=len(rows),programmatic=turn_signals.summarize(rows),
                reserved=reserved,eligible=len(rows)-reserved,annotations=len(annotations),
                annotated_turns=sum(bool(r["annotations"]) for r in rows),
                per_question={k:dict(Counter(v["answer"] for a in annotations for v in a["ratings"] if v["id"]==k))
                              for k in (*REQUIRED,"2.2")})


def probe_rows(lib, manifests):
    path = ROOT/"runs/pause-probe/pairs.json"
    if "kokoro" not in manifests or not path.exists():
        return []
    probe = json.loads(path.read_text())
    current = manifests["kokoro"]
    check(probe["source"]==current["output"] and probe["code"]==digest(ROOT/"tools/gap_probe.py")
          and probe["metric"]==digest(ROOT/"preval/gaps.py") and probe.get("scorer")==digest(ROOT/"preval/forced.py")
          and probe.get("recognizer")==current["recognizer"] and probe.get("limits")==[THETA,WORST],
          "Stale timing comparison. Re-run tools/gap_probe.py.")
    expected = {r["id"] for r in lib.runs["kokoro"] if is_abbreviation(lib.items[r["id"]])
                and r["chosen_raw"].count(". ")==1}
    rows = probe["rows"]
    check(len(rows)==len(expected) and {r["item"] for r in rows}==expected,"Incomplete timing comparison")
    for r in rows:
        for arm in r["arms"].values():
            wav=ROOT/arm["path"]
            check(digest(wav)==arm["sha256"] and measure(wav)["gap_ms"]==arm["gap_ms"], "Stale timing audio")
        for prefix in ("","expanded_"):
            a,b = (r["arms"][prefix+k] for k in ("retained","removed"))
            check(a["plan"].replace(". "," ",1)==b["plan"] and
                  b["gap_ms"]-a["gap_ms"]==r[prefix+"change_ms"], "Unmatched punctuation comparison")
    return rows


def is_abbreviation(it):
    return it["attrs"].get("type")=="abbreviation" and it["target"].endswith(".") and bool(it["suffix"].strip(". "))


def paired_summary(rows):
    result={}
    for prefix in ("","expanded_"):
        arms = [(r["arms"][prefix+"retained"],r["arms"][prefix+"removed"]) for r in rows]
        changes = [b["gap_ms"]-a["gap_ms"] for a,b in arms]
        result[prefix.rstrip("_") or "original"] = dict(
            pairs=len(arms), shorter=sum(d<0 for d in changes), median_change_ms=median(changes),
            pass_with=sum(a["word_screen"] for a,b in arms), pass_without=sum(b["word_screen"] for a,b in arms),
            both_pass=sum(a["word_screen"] and b["word_screen"] for a,b in arms),
            shorter_and_both_pass=sum(a["word_screen"] and b["word_screen"] and d<0 for (a,b),d in zip(arms,changes)),
            sensitivity={db:median(b["sensitivity_ms"][db]-a["sensitivity_ms"][db] for a,b in arms)
                         for db in ("-35","-45")})
    return result


def fraction(n,d):
    return f"{n}/{d}" if d else "—"


def gap_controls():
    """Compare edited files with the exact clean sources selected by tools/known_answer.py."""
    d = ROOT/"runs/known"
    gold = [r for r in read_lines(d/"gold.jsonl") if r["kind"]=="planted_pause"]
    if not gold or not (d/"audio").exists():
        return None
    scores = {r["clip"]:r for r in read_lines(d/"results.jsonl")}
    cache = json.loads((d/"synth.json").read_text())
    before=after=flags=0
    for row in gold:
        edited = row["clip"]
        original = cache[edited]["source"]
        check(original==row["item"]+"__accepted" and scores[original]["pass"] and scores[original]["fidelity"],
              "Mismatched pause control. Re-run tools/known_answer.py.")
        before += measure(d/"audio"/(original+".wav"))["gap_ms"] >= REVIEW_MS
        after += measure(d/"audio"/(edited+".wav"))["gap_ms"] >= REVIEW_MS
        flags += not scores[edited]["pass"]
    return dict(n=len(gold), edited_word_flags=flags, edited_gaps=after, original_gaps=before)


def timing_report(data, rows, folder):
    if not rows:
        return []
    pair = data["timing"]
    lines = ["## A period can change the spacing even when the target word passes", "",
             "**[Play the paired replies and compare their waveforms](timing.html)**", "",
             f"Kokoro kept an internal period in {len(rows)} of {data['abbreviations']} mid-sentence abbreviations. "
             "For each one, we generated the complete reply with and without that marker. We repeated the test "
             "with a reference pronunciation supplied. Each pair shares the same sound sequence, voice, style vector, speed and seed.", "",
             "| Pronunciation plan | Targets passed with period | Passed without | Shorter gap without | Median change |",
             "|---|---:|---:|---:|---:|"]
    for kind, name in (("original","Model choice"), ("expanded","Reference supplied")):
        p=pair[kind]
        n=p["pairs"]
        lines.append(f"| {name} | {p['pass_with']}/{n} | {p['pass_without']}/{n} | {p['shorter']}/{n} | {p['median_change_ms']:+g} ms |")
    p = pair["expanded"]
    lines += ["", f"With the reference supplied, **{p['shorter_and_both_pass']} of {p['both_pass']} pairs that passed the word check both ways** "
              "had a shorter gap without the period. The median change across all reference pairs was "
              f"{p['sensitivity']['-35']:+g} ms at −35 dB and {p['sensitivity']['-45']:+g} ms at −45 dB.", ""]
    example = next((r for r in rows if r["item"]=="number-abbreviation-blvd"),None)
    if example:
        def audio(name,title):
            a=example["arms"]["expanded_"+name]
            return f"[{title} · {a['gap_ms']} ms](timing.html)"
        lines += [f"**{example['text']}**", "Both clips use the reference for “Boulevard”. "
                  +audio("retained","With period")+" · "+audio("removed","Without period"), ""]
    lines += ["This test measures the longest internal quiet interval anywhere in the reply. The interval may move. "
              "Some pauses help comprehension. These exploratory re-renders establish a timing change only.", "",
              "**What to test next**", "Give each listener one randomly assigned version. Ask where and when to turn before "
              "revealing the script. Compare first-hearing detail recovery, effort and actionability. "
              "If listeners lose the qualifier, collect new directions with the same abbreviation inside and at the end of a sentence. "
              "Label both the expansion and where the instruction continues. Keep related roads and sentence patterns in one split.", ""]
    return lines


def markdown(data, rows, folder, turns):
    counts=data["systems"]
    guide=os.path.relpath(ROOT/"rubric/index.html",folder)
    lines=["# Can drivers follow the complete reply?", "",
           "We screened scripted text-to-speech replies in quiet. These runs test the output side of a car assistant. "
           "They cannot show what it understood from a driver’s speech.", "",
           "[Open the interactive report and add reviews](report.html) · [Annotate replies](annotation.html)", ""]
    lines += briefing.findings(data)
    lines += ["## Human judgments", ""]
    if data["annotations"]:
        lines += [f"**{data['annotations']} completed reviews of {data['annotated_turns']} distinct replies.** "
                  "The downloads preserve individual answers, linked words, spans and notes. No consensus rule is applied.", ""]
    else:
        lines += ["**No human ratings have been submitted for this version.**", ""]
    lines += briefing.human_table(data, turns)
    lines += ["We set aside related practice examples, previously reviewed words and the abbreviation study.", "",
              f"The annotation pilot includes **{data['pilot_size']} replies** sampled by category and voice, independently of automatic signals. "
              "Use it to evaluate the rubric. Its sampling mix cannot estimate the error rate in traffic.", "",
              "[Annotate the full replies](annotation.html) · [Open the rubric](annotation.html#judgment)", "",
              "Reviewers see the transcript and can replay the recording. Interpret their clarity and effort ratings "
              "as assisted judgments. A separate blind study would be needed to measure what drivers recover unaided.", ""]
    lines += ["## Programmatic checks across the whole reply", "",
              "Every available reply is measured independently of reviewer assignments. None of these observations supplies "
              "an answer to a rubric question. Timing uses the waveform alone. The sound comparison reuses stored recognizer output.", "",
              "| Voice | Timed | With a gap | No gap that long | Median speech window | Median longest stretch between gaps |",
              "|---|---:|---:|---:|---:|---:|"]
    def milliseconds(n):
        return "—" if n is None else f"{n:g} ms"
    for s,c in counts.items():
        m=c["programmatic"]
        lines.append(f"| {label(s)} | {m['timed']}/{m['replies']} | {m['with_gap']} | {m['without_gap']} | "
                     f"{milliseconds(m['median_speech_window_ms'])} | {milliseconds(m['median_longest_stretch_ms'])} |")
    lines += ["", f"**Internal gaps.** Measure the whole waveform in {FRAME_MS} ms frames. List each stretch of quiet "
              f"at least {REVIEW_MS} ms long below {CUTOFF_DB} dB relative to the loudest frame. Ignore padding at both ends. "
              "The duration threshold is descriptive. Pauses can help comprehension.", "",
              "**Uninterrupted speech.** Record the longest stretch without a gap of that length and the time between the "
              "first and last active frames. A short reply can naturally have no pause.", "",
              "| Voice | Complete comparisons | Unavailable | Median edits per reference sound |",
              "|---|---:|---:|---:|"]
    for s,c in counts.items():
        m=c["programmatic"]
        distance=m["median_phone_distance"]
        shown="—" if distance is None else f"{distance:.3f}"
        lines.append(f"| {label(s)} | {m['with_phone_estimate']}/{m['replies']} | "
                     f"{m['replies']-m['with_phone_estimate']} | {shown} |")
    lines += ["", "**Sound comparison.** Compare the estimated sequence for the entire reply with the closest full script "
              "reference. Count the fewest sound additions, removals or replacements after mapping to a shared sound inventory "
              "without stress. Divide by the number of reference sounds. The median is the middle score across replies. "
              "The reference includes the surrounding sentence and known alternatives "
              "for the benchmark word. Dialect, word reductions, incomplete references and recognition errors can all change the distance. "
              "An unmapped sound or stale estimate makes the comparison unavailable.", "",
              "For context-dependent words, the script and prior context help establish what the assistant meant. A distance alone "
              "cannot establish that it chose the wrong reading. [Full measurements and timestamps](programmatic.jsonl)", "",
              "## Separate experiments using the earlier word benchmark", "",
              "These experiments test what the earlier word checker might overlook. They do not assign whole-reply verdicts.", ""]
    controls = data["gap_controls"]
    if controls:
        lines += ["### Can a word pass with a break in the middle?", "",
                  f"We inserted 350 ms of silence inside each of {controls['n']} targets that originally passed. "
                  f"The word check flagged {controls['edited_word_flags']} edits. The gap check flagged "
                  f"{controls['edited_gaps']} edited replies and {controls['original_gaps']} original replies. "
                  "The controls measure whether the checks detect this particular edit. Driver comprehension needs a listening test.", ""]
    lines += timing_report(data,rows,folder)
    lines += briefing.training_section(data)
    dataset_guide = os.path.relpath(ROOT/"data/DATASET.md",folder)
    lines += ["## What data should we collect?", "",
              "[Explore the sample and download the reader labels](report.html#dataset) · "
              f"[Dataset design, splits and verification](<{dataset_guide}>)", "",
              "Only paired number sentences have approved text targets for learning. "
              "The separate synthetic recordings cover all six categories and await review. "
              "Keep the evaluation replies, reviewer examples and their close variants outside training.", ""]
    lines += [f"## [Human and audio-judge rubric](<{guide}>)", "",
              "Each reviewer evaluates every word and the meaning of the whole reply. Selected words and time spans locate "
              "problems within that one review. An audio judge can answer the same questions except for personal listening effort. "
              "A text judge with estimated IPA can suggest a contextual mismatch but cannot report hearing the audio.", "",
              "The [summary](summary.json) and [turn records](ledger.jsonl) contain analyst information. "
              "Share only the annotation page with reviewers.", ""]
    return "\n".join(lines)


def build(system=None, reviews=None, out=None):
    lib = Library()
    if system:
        systems = list(dict.fromkeys(system.split(",")))
        for name in systems:
            check(name in lib.runs, f"Missing or invalid run {name}. {lib.excluded.get(name, [])[:2]}")
    else:
        check(not lib.excluded, "Fix incomplete runs before comparing them: "+", ".join(lib.excluded))
        primary = ["kokoro", "supertonic-3"]
        systems = primary if all(s in lib.runs for s in primary) else list(lib.runs)
    check(systems, "Run python -m preval all --system kokoro first")
    version = rubric_version()
    study = {i["lemma"] for i in lib.items.values() if is_abbreviation(i)}
    turns, manifests = collect(lib, systems, version, reservations(lib) | study)
    pairs = probe_rows(lib, manifests)
    eligible = {uid for uid,r in turns.items() if not r["reserved"]}
    path = Path(reviews) if reviews else ROOT/"reviews/turns.jsonl"
    chosen = pilot(turns)
    annotations = {}
    if reviews or path.exists():
        check(path.is_file(),f"Missing review file {path}")
        annotations = import_annotations(path,{uid:turns[uid] for uid in chosen},version)
    folder = Path(out) if out else ROOT/"reports/turns"
    if annotations and (ROOT/"reports/demo").resolve() in (folder.resolve(), *folder.resolve().parents):
        raise ValueError("Store ratings outside the public demo. Use --out reports/private.")
    pilot_dir = "pilot-"+fingerprint(chosen)[:10]
    for uid,r in turns.items():
        r["pilot"]=uid in chosen
        r["annotations"]=annotations.get(uid,[])
    data = dict(version=version, bank=lib.bank_id, inputs={s:m["output"] for s,m in manifests.items()},
                review_digest=digest(path) if path.exists() else None,
                annotations=sum(map(len,annotations.values())),annotated_turns=len(annotations),
                pilot_size=len(chosen), pilot_dir=pilot_dir,
                systems={s:measurements([r for r in turns.values() if r["system"]==s]) for s in systems},
                timing=paired_summary(pairs) if pairs else None,
                gap_controls=gap_controls() if "kokoro" in systems else None,
                abbreviations=sum(is_abbreviation(it) for it in lib.items.values()))
    data["reviewers"] = evidence.review_summary(turns)
    data["agreement"] = evidence.inter_rater(turns)
    data["diagnostics"] = evidence.compare_systems(lib, systems, turns)
    data["controls"] = evidence.controls(lib) if "kokoro" in systems else {}
    data["learning"] = evidence.studies(data["inputs"])
    data["collection"] = evidence.collection_signals(lib.items, turns, data["learning"])
    packets(lib,turns,chosen,folder/pilot_dir,version)
    if pairs:
        comparison(pairs,data["timing"],folder/"timing.html")
    write(folder/"programmatic.jsonl",as_lines(dict(turn=uid,**{k:r[k] for k in
          ("system","item","sha256","transcript","context","timing","phones")}) for uid,r in turns.items()))
    write(folder/"ledger.jsonl",as_lines(dict(turn=uid,version=version,**r) for uid,r in turns.items()))
    methods = markdown(data,pairs,folder,turns)
    briefing.report(data, turns, chosen, pairs, folder, methods)
    write(folder/"summary.json",as_json(data))
    write(folder/"report.md",methods)
    for s,c in data["systems"].items():
        print(f"{label(s)}: {c['programmatic']['timed']}/{c['total']} replies timed, "
              f"{c['programmatic']['with_phone_estimate']} complete phone comparisons")
    print(f"{len(turns)} outputs, {len(eligible)} eligible, {len(chosen)} pilot clips in {folder/pilot_dir}")
    print(f"{data['annotations']} guided annotations on {data['annotated_turns']} distinct replies")
    print(folder/"annotation.html")
    print(folder/"report.md")
    print(folder/"report.html")
    return data
