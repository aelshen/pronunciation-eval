"""Build the offline, full-turn rubric from its Markdown sources. No model calls."""
import argparse
from array import array
import base64
from html import escape
import io
import json
from pathlib import Path
import re
import sys
import wave

from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VIEW = HERE / "view"
PAGE = HERE / "index.html"
MD = MarkdownIt(options_update={"html": False}).enable("table")
ANSWERS = ["Yes", "No", "Does not apply", "Can’t tell"]
EFFORT = ["Low", "Moderate", "High"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sections(text, prefix="## "):
    """Order and headings in FRAMEWORK.md define the navigation tree."""
    parts = re.split(r"^" + prefix + r"(.+?)\n", text.strip(), flags=re.M)
    return parts[0].strip(), dict(zip(parts[1::2], map(str.strip, parts[2::2])))


def read_framework():
    _, chunks = sections((ROOT / "FRAMEWORK.md").read_text())
    intro, human = sections(chunks["Human or LLM judgment"], "### ")
    signals, examples = sections(chunks["Programmatic checks"], "### ")
    chunks.update(human)
    chunks.update(examples)
    chunks["Human or LLM judgment"] = intro
    chunks["Programmatic checks"] = signals
    rules, checks = {}, {}
    for heading, body in chunks.items():
        match = re.fullmatch(r"Rule (\d+) · (.+)", heading)
        if not match:
            continue
        number, title = match.groups()
        # The framework uses both question tables and inline questions.
        rows = re.findall(r"^\| (\d+\.\d+) (.+?) \| (.+?) \|$|^\*\*(\d+\.\d+) (.+?)\.\*\* (.+)$", body, re.M)
        rules[number] = {"title": title, "ids": []}
        for row in rows:
            ident, label, question = [part for part in row if part]
            require(ident.startswith(number + ".") and ident not in checks, "Invalid criterion " + ident)
            checks[ident] = {"name": label, "question": question, "rule": number}
            rules[number]["ids"].append(ident)
        require(rows, "No questions under " + heading)
    require(rules and "2.2" in checks, "Missing framework headings")
    return rules, checks, chunks


def index_rows(path, key):
    rows = (json.loads(line) for line in (ROOT / path).read_text().splitlines())
    return {row[key]: row for row in rows}


def expert_example(audio):
    """The practice edit records boundaries on its *original* full-length source."""
    synth = json.loads((HERE / "audio/controls.json").read_text())["expert"]
    timing = synth["borrowed-fajita__planted_cut_short"]
    key = timing["source"]
    require(key == "borrowed-fajita__accepted", "Check the timing source")
    tokens = synth[key]["phones"]
    require(tokens[19:27] == "k f ɪ h iː ɾ ə p".split(), "Review the recognizer suggestion for fajita")
    with wave.open(io.BytesIO(base64.b64decode(audio[key]))) as stream:
        require(stream.getsampwidth() == 2, "Expected 16-bit audio for the waveform")
        rate = stream.getframerate()
        samples = array("h", stream.readframes(stream.getnframes()))
        if sys.byteorder != "little":
            samples.byteswap()
    start, end = map(int, timing["text"].split("|")[-2:])
    require(0 <= start < end <= len(samples), "Timing lies outside the full recording")
    require([round(t / rate, 3) for t in (start, end)] == timing["span"], "Inconsistent time span")
    width = 560
    peak = max(map(abs, samples))
    bars = []
    for i in range(width):
        segment = samples[i * len(samples) // width:(i + 1) * len(samples) // width]
        bars.append(round(max(map(abs, segment)) * 40 / peak))
    return {"clip": key, "start": start / rate, "end": end / rate, "duration": len(samples) / rate,
            "bars": bars, "suggestion": "".join(tokens[20:26])}


class Clips:
    """Keep one copy per recording. The standalone page can supply ignored WAVs on a fresh checkout."""

    def __init__(self):
        self.items = index_rows("data/items.jsonl", "id")
        self.controls = json.loads((HERE / "audio/controls.json").read_text())["controls"]
        self.extra = json.loads((HERE / "audio/requests.json").read_text())
        self.audio = {}
        self.cached = None

    def embedded(self, key):
        if self.cached is None:
            before = PAGE.read_text() if PAGE.exists() else ""
            match = re.search(r'<script id="recordings" type="application/json">(.*?)</script>', before)
            self.cached = json.loads(match[1]) if match else {}
        require(key in self.cached, f"Missing WAV {key}. See rubric/README.md.")
        return base64.b64decode(self.cached[key], validate=True)

    def attach(self, sentence, links):
        (play, path), (caption, source) = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", links)
        require(play == "Play the full reply", "Missing practice link")
        audio = HERE / path
        key = audio.stem
        plain = sentence.replace("**", "").strip("“”")
        if path.startswith("../runs/known/audio/"):
            control = self.controls[key]
            item = self.items[control["item"]]
            require(plain == item["text"], f"Script mismatch for {key}")
            pool = "wrong" if control["kind"] == "wrong" else "accepted"
            require(control["fidelity"] and control["form"] in item[pool], f"Invalid control {key}")
            require(f'**{item["target"]}**' in sentence, f"Wrong highlight for {key}")
        else:
            require(path == "audio/" + key + ".wav", "Unexpected audio source")
            require(self.extra[key]["script"] == plain, f"Script mismatch for {key}")

        if "#L" in source:
            guide, line = source.split("#L")
            row = (HERE / guide).read_text().splitlines()[int(line) - 1]
            word = sentence.split("**")[1]
            require(row.split(" | ")[0].lower() == word.lower(), f"Check {source} for {word}")
            require(caption.split(", line")[1].strip("s ").split()[0] == line, f"Wrong line for {key}")
            citation = "Draft guide · " + Path(guide).name + " · " + caption.split(", ")[1]
        else:
            require(key == "boulevard" and "Take 314 Boulevard" in (ROOT / "FRAMEWORK.md").read_text(),
                    "Check the Boulevard example")
            citation = "Framework example · simulated route context"

        if key not in self.audio:
            raw = audio.read_bytes() if audio.exists() else self.embedded(key)
            with wave.open(io.BytesIO(raw)) as stream:
                require(stream.getnframes() > 0 and stream.getnchannels() == 1, f"Check {path}")
            self.audio[key] = base64.b64encode(raw).decode()
        return key, citation


def read_case(case, clips):
    heading, sentence, bullets = case.split("\n\n")
    letter, title = heading.split(" · ")
    lines = bullets.splitlines()
    pairs = [re.fullmatch(r"- \*\*(.+?)\*\* · (.+)", line).groups() for line in lines[:-1]]
    context = pairs.pop(0)[1] if pairs[0][0] == "Driver context" else ""
    signs = []
    if pairs[0][0] == "Left sign":
        require(context and pairs[1][0] == "Right sign", "Incomplete sign pair in " + heading)
        signs = [pairs.pop(0)[1], pairs.pop(0)[1]]
    (cue, observation), (evidence, clue), (answer, reason), (delta, change) = pairs
    require(evidence == "Evidence" and delta == "What changes it", "Check case " + heading)
    require(answer in EFFORT + ANSWERS[2:] + ["Clear Yes", "Clear No", "Borderline Yes", "Borderline No"],
            "Unexpected ruling " + answer)
    if answer.startswith("Borderline"):
        require(reason.startswith("Answer " + answer.split()[1] + "."), "Missing ruling in " + heading)
    clip, source = clips.attach(sentence, lines[-1])
    return {"id": letter, "title": title, "sentence": MD.renderInline(sentence), "context": context, "signs": signs,
            "cue": cue, "observation": observation, "evidence": clue, "answer": answer, "reason": reason,
            "change": change, "clip": clip, "source": source}


def link_checks(text, checks):
    def replace(match):
        ident = match[1]
        require(ident in checks, "Unknown criterion " + ident)
        return f"[{ident} · {checks[ident]['name']}](#{ident})"
    return re.sub(r"\b(\d+\.\d+)(?: · (?:[A-Z][a-z]+(?: [a-z]+)?))?", replace, text)


def read_check(path, checks, clips):
    intro, chunks = sections(path.read_text())
    heading, _, question, scope = intro.split("\n\n")
    ident, title = heading.removeprefix("# ").split(" · ")
    require(ident in checks and path.name.startswith(ident + "-"), "Unknown check " + ident)
    require(question == "**" + checks[ident]["question"] + "**", "Question differs from framework " + ident)
    require(len(title.split()) <= 7 and len(question.split()) <= 30, "Shorten heading or question " + ident)
    matrix, note = chunks["How to decide"].split("\n\n")
    rows = [list(map(str.strip, line.strip("|").split("|"))) for line in matrix.splitlines()[2:]]
    is_effort = ident == "2.2"
    require([row[0] for row in rows] == (EFFORT if is_effort else ANSWERS), "Answer order " + ident)
    require(all(len(row) == 3 and len(" ".join(row).split()) <= 45 for row in rows), "Check row length " + ident)
    if not is_effort:
        require(rows[1][1].startswith("At least one"), "Specify what fails " + ident)
    notice, blocks = sections(chunks["Worked cases"], "### ")
    cases = [read_case(name + "\n\n" + body, clips) for name, body in blocks.items()]
    require([case["id"] for case in cases] == list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(cases)]),
            "Order case letters " + ident)
    answers = {case["answer"] for case in cases}
    if is_effort:
        require(answers == set(EFFORT), "Cover all effort ratings")
    else:
        require(answers >= {"Clear Yes", "Clear No"} and any(x.startswith("Borderline") for x in answers),
                "Missing pass, fail or borderline example " + ident)
    outside, limit = chunks["What belongs elsewhere"].split("\n\n")
    return ident, dict(title=title, scope=MD.render(scope), decision=MD.render(matrix),
                       note=MD.render(note), evidence=MD.render(chunks["Evidence"]),
                       outside=MD.render(link_checks(outside, checks)), limit=MD.render(limit),
                       notes=MD.render(chunks["Scoring notes"]), cases=cases, notice=notice, diagnostic=is_effort)


def encoded(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")


def build(payload=None):
    rules, checks, framework = read_framework()
    clips = Clips()
    for path in sorted(HERE.glob("[0-9].*-*.md")):
        ident, content = read_check(path, checks, clips)
        require("cases" not in checks[ident], "Duplicate criterion " + ident)
        checks[ident].update(content)
    for ident, check in checks.items():
        require("cases" in check, "Missing page for " + ident)
    story = {"rules": rules, "checks": checks, "expert": expert_example(clips.audio)}
    preview = (VIEW / "annotation.html").read_text()
    if payload is None:
        payload = json.loads((HERE / "audio/review-turn.json").read_text())
    replacements = {
        "ANNOTATION": escape(preview.replace("__TASK__", encoded(payload)), quote=True),
        "BOOK": encoded(story), "CLIPS": encoded(clips.audio),
        "JUDGMENT": MD.render(framework["Human or LLM judgment"]),
        "MEASUREMENTS": MD.render(framework["Programmatic checks"]),
        "CONTEXT_CHECK": MD.render(framework["Contextual pronunciation"]),
        "SCORE": MD.render(framework["How a turn counts"]),
        "IMPACT": MD.render(framework["How much an error matters"]),
        "EXTRA": MD.render(framework["What the checks missed"]),
        "STYLES": (VIEW / "style.css").read_text(), "SCRIPT": (VIEW / "review.js").read_text(),
    }
    require(":root{" in replacements["STYLES"] and "#taskFrame" in replacements["STYLES"]
            and "function navigate(" in replacements["SCRIPT"], "Check the stylesheet and navigation script")
    html = (VIEW / "page.html").read_text()
    for key, value in replacements.items():
        marker = "{{" + key + "}}"
        require(marker in html, f"Missing placeholder {marker}")
        html = html.replace(marker, value)
    require("{{" not in html, "Unresolved placeholder in view")
    print(f"{len(rules)} rules, {len(checks)} checks, {sum(not c['diagnostic'] for c in checks.values())} scored,"
          f" {sum(len(c['cases']) for c in checks.values())} cases, {len(clips.audio)} unique clips.")
    return html


def annotation_page(output):
    """Use the same offline interface, with annotation selected on first open."""
    return output.replace('data-start="rubric"', 'data-start="annotation"', 1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the published page without writing it")
    args = parser.parse_args()
    output = build()
    review = ROOT / "reports/turns/review-one.html"
    entry = annotation_page(output)
    if args.check:
        require(review.exists() and review.read_text()==entry, "Rebuild the one-reply annotation page")
        require(PAGE.exists() and PAGE.read_text() == output, "Rebuild with .venv/bin/python rubric/build.py")
        print("Verified rubric/index.html against the Markdown, source rows and available recordings.")
    else:
        PAGE.write_text(output)
        review.parent.mkdir(exist_ok=True, parents=True)
        review.write_text(entry)
        print("Wrote rubric/index.html")
