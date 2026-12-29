"""Export the public demo to an empty directory for static hosting."""
import argparse
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
PUBLIC = (
    "reports/demo/annotation.html",
    "reports/demo/report.html",
    "reports/demo/timing.html",
    "reports/qa/annotation.html",
    "reports/qa/report.html",
    "reports/turns/review-one.html",
    "rubric/index.html",
    "output/pdf/pronunciation-report.pdf",
    "output/pronunciation-sample.zip",
)
INDEX = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pronunciation in a car assistant</title>
<meta http-equiv="refresh" content="0; url=reports/demo/annotation.html#report">
<p><a href="reports/demo/annotation.html#report">Open the interactive pronunciation report</a></p>
<p><a href="output/pdf/pronunciation-report.pdf">Read the PDF</a></p>
</html>
"""


def build(out):
    # Never publish a workspace, a custom run or a directory containing stale files.
    out = out.resolve()
    if out.exists() and any(p.name != ".git" for p in out.iterdir()):
        raise ValueError("Choose an empty output directory.")
    for name in PUBLIC:
        src = ROOT / name
        if not src.is_file() or src.resolve() != src:
            raise ValueError(f"Expected a regular project file at {name}")

    report = (ROOT / "reports/demo/report.html").read_text()
    raw = report.split('<script id="evidence" type="application/json">', 1)[1].split("</script>", 1)[0]
    packet = json.loads(raw)
    data = packet["data"]
    if data != json.loads((ROOT / "reports/demo/summary.json").read_text()):
        raise ValueError("Rebuild the demo. The interactive report and summary disagree.")
    if ("savedCalibration" in packet or data["annotations"] or data["reviewers"] or data["review_digest"]
            or 'id="toNotes"' in report or 'id="notes"' in report):
        raise ValueError("The public demo must have no saved ratings or presenter notes.")

    for name in PUBLIC:
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, dest)
    (out / "index.html").write_text(INDEX)
    (out / ".nojekyll").touch()
    print(f"Public demo ready in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Empty directory for the public site")
    build(parser.parse_args().directory)
