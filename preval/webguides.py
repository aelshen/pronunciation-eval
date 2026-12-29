"""Build offline reading views into the existing report. No runtime file requests."""
from html import escape
import os
import re
from urllib.parse import quote

from markdown_it import MarkdownIt

from . import ROOT


def chapters(source):
    """Use the same section boundaries as the source documents."""
    parts = re.split(r"^## (.+)$", source, flags=re.M)
    return [(title.strip(), body.strip()) for title, body in zip(parts[1::2], parts[2::2])]


def render_text(source, links):
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = md.parse(source)
    for token in tokens:
        if token.type != "inline":
            continue
        opening = "a"
        for child in token.children:
            if child.type == "link_open":
                dst = child.attrGet("href")
                # Only approved web views and downloads get a live link.
                href = links.get(dst)
                if href:
                    child.attrSet("href", href)
                    if href.endswith(".zip"):
                        child.attrSet("download", "")
                    elif not href.startswith("#"):
                        child.attrSet("target", "_blank")
                        child.attrSet("rel", "noopener")
                else:
                    child.tag = "span"
                    child.attrs = {}
                opening = child.tag
            elif child.type == "link_close":
                child.tag = opening
    html = md.renderer.render(tokens, md.options, {})
    return (html.replace("<table>", '<div class="data" tabindex="0" role="region" aria-label="Scrollable table"><table>')
                .replace("</table>", "</table></div>"))


def guide(key, title, description, entries, links, actions=""):
    nav, content = [], []
    for slug, label, heading, body, jump in entries:
        nav.append(f'<a href="#{key}/{slug}">{escape(label)}</a>')
        if jump:
            dest, text = jump
            jump = f'<a class="button" href="{dest}">{escape(text)} →</a>'
        content.append(
            f'<div data-chapter="{slug}" hidden><div class="row chapterHead">'
            f'<h2 tabindex="-1">{escape(heading)}</h2>{jump or ""}</div>'
            f'{render_text(body, links)}</div>')
    return (f'<article id="{key}" class="webGuide noPrint" hidden>'
            f'<div class="row guideHead"><h1>{escape(title)}</h1>{actions}</div>'
            f'<p class="muted">{escape(description)}</p><div class="guideGrid">'
            f'<div class="guideIndex" role="navigation" aria-label="{escape(title)} chapters">'
            + "".join(nav) + '</div><div class="chapterText">' + "".join(content) + '</div></div></article>')


def build(folder, methods, data):
    folder = folder.resolve()
    def local(path):
        return quote(os.path.relpath(ROOT/path, folder))
    sample = local("output/pronunciation-sample.zip")
    study = "#study" if data["learning"] else local("reports/demo/report.html")+"#study"
    findings = "#results" if set(data["systems"]) == {"kokoro","supertonic-3"} else local("reports/demo/report.html")+"#results"
    links = {
        "reading_study/supervision.jsonl": "#dataset", "collection/examples.jsonl": "#dataset",
        "collection/audio": "#dataset", "collection/requests.psv": "#spec/fields",
        "reading_study/DESIGN.md": study, "../reports/demo/report.md": findings,
        "../reports/learning/kokoro.md": study, "../reports/learning/supertonic-3.md": study,
        "report.html#dataset": "#dataset", "report.html": "#reviews",
        "annotation.html": "annotation.html", "annotation.html#judgment": "annotation.html#judgment",
        "timing.html": "timing.html", "reports/private/report.html#dataset": "#dataset",
        "reports/qa/report.html": local("reports/qa/report.html"), "data/DATASET.md": "#spec",
        os.path.relpath(ROOT/"data/DATASET.md",folder): "#spec", "README.md#run-locally": "#method/run",
    }
    actions = '<div class="buttons"><a class="button" href="#dataset">Explore pairs</a>'
    if (ROOT/"output/pronunciation-sample.zip").is_file():
        links["output/pronunciation-sample.zip"] = sample
        actions += f'<a class="button primary" href="{sample}" download>Download sample ZIP</a>'
    actions += "</div>"
    source = (ROOT/"data/DATASET.md").read_text()
    # Fixed web destinations let the report link directly to a collection decision.
    topics = {
        "From findings to the next delivery": ("priorities","Findings → data"),
        "What exists today": ("contents","What’s included"),
        "How to use the sample": ("use","How to use it"),
        "Local names, aliases and abbreviations": ("local","Local names & aliases"),
        "Where to draw the line on borrowed words": ("borrowed","Borrowed words"),
        "Driver speech is a separate evaluation": ("input","Driver speech · next study"),
        "What one production record needs": ("labels","Labeling a full reply"),
        "Keeping the evaluation independent": ("splits","Keeping tests separate"),
        "How to iterate": ("iterate","Training and retesting"),
    }
    # The dataset uses Markdown headings and the private walkthrough uses app links.
    for heading, (slug, _) in topics.items():
        anchor = heading.lower().replace(",", "").replace(" ", "-")
        dest = f"#spec/{slug}"
        links["#" + anchor] = links[dest] = dest
    # External citations are ordinary links. Guides and results still work offline.
    links.update({url:url for url in re.findall(r"\]\((https://[^)\s]+)\)",source)})
    entries = []
    for i,(title,body) in enumerate(chapters(source)):
        slug,label = topics.get(title,(f"part-{i+1}",title))
        if i==0:
            intro = source.split("## ",1)[0].strip().split("\n\n")[-1]
            body = intro+"\n\n"+body
        entries.append((slug,label,title,body,None))
    order = ["priorities","contents","local","borrowed","input","use","labels","splits","iterate"]
    entries.sort(key=lambda item:order.index(item[0]) if item[0] in order else len(order))
    fields = chapters((ROOT/"data/collection/README.md").read_text())
    entries.append(("fields", "Field guide", "Reading the sample files",
                    "\n\n".join(f"### {title}\n\n{body}" for title,body in fields), None))
    spec = guide("spec","Dataset specification",
                 "Use the evaluation to decide what to verify, what to collect and what to test on new speakers and routes.",
                 entries,links,actions)

    method_entries = []
    for i, (heading, body) in enumerate(chapters(methods)):
        if heading.startswith("[Human and audio-judge"):
            heading = "Human and audio-judge rubric"
        short = {"Programmatic checks across the whole reply":"Whole-reply checks",
                 "Separate experiments using the earlier word benchmark":"Controlled edits",
                 "A period can change the spacing even when the target word passes":"Abbreviation timing",
                 "Can a model learn which number reading fits?":"Reader training",
                 "What data should we collect?":"Data collection",
                 "Human and audio-judge rubric":"Rubric"}.get(heading, heading)
        if heading=="Human judgments":
            # Imported ratings can change while the report is open. Keep one live view.
            body = ("See [Human review](report.html) for current ratings and reviewer comparisons.\n\n"
                    "Only submitted judgments count toward the results. Unresolved replies stay separate.")
        method_entries.append((str(i+1),short,heading,body,None))
    run = dict(chapters((ROOT/"README.md").read_text())).get("Run locally")
    if run:
        method_entries.insert(0, ("run","Run a new voice","Run a new voice",run,None))
    method = guide("method","Methods and results","Inspect this run or follow the setup instructions for a new voice.",
                   method_entries,links)

    # Only the presenter's designated report may read the local walkthrough.
    notes = ""
    source = ROOT/"START_HERE.md"
    if folder == (ROOT/"reports/private").resolve() and source.is_file() and data["reviewers"]:
        pages = [("results","Findings"), ("reviews","Human review"), ("pauses","Timing"),
                 ("study","Training"), ("dataset","Dataset"), ("run","Reproducibility"),
                 ("gaming","Gaming the checks"), ("limits","Limitations")]
        entries = []
        for (slug,label),(title,body) in zip(pages,chapters(source.read_text())):
            if title=="Files and rollback":
                break
            body = body.split("\n\n[Dataset design]",1)[0]
            if slug=="dataset":
                body += "\n\n[Open the dataset specification](data/DATASET.md)"
            jump = ("#"+slug, "View "+label.lower()) if len(entries)<5 else None
            entries.append((slug, label, label if jump else title, body, jump))
        notes = guide("notes","Presenter notes",
                      "Private walkthrough for the original pilot. These notes stay out of the printed report.",
                      entries,links,'<a class="button" id="detachNotes" target="_blank" rel="noopener" href="#notes">Open separately ↗</a>')
    return spec+method+notes, bool(notes)
