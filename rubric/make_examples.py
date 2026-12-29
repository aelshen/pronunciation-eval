"""Render only the two extra rubric demonstrations with the existing offline voice."""
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
os.environ["HF_HUB_OFFLINE"] = "1"

from preval.phones import to_misaki
from preval.systems import Kokoro


def main():
    # Change primary stress alone in the request for the bank's espresso sentence.
    rows = (json.loads(s) for s in (ROOT / "data/items.jsonl").read_text().splitlines())
    item = next(row for row in rows if row["id"] == "borrowed-espresso")
    if item["accepted"][0] != "EH0 S P R EH1 S OW0".split():
        raise ValueError("Check the espresso reference before rendering the contrast.")
    stress = to_misaki("EH1 S P R EH0 S OW0".split())
    jobs = {
        "espresso-first": (item["text"], f"{item['prefix']}[espresso](/{stress}/){item['suffix']}"),
        "boulevard": ("Take 314 Boulevard.", "Take three fourteen Boulevard."),
    }
    out = HERE / "audio"
    out.mkdir(exist_ok=True)
    actor = Kokoro("af_heart")
    manifest = {}
    for stem, (script, request) in jobs.items():
        result = actor.synth(request, out / f"{stem}.wav")
        if stem == "espresso-first" and stress not in result["chosen"]:
            raise ValueError("The voice did not accept the stress request.")
        manifest[stem] = {"script": script, "request": request, "plan": result["chosen"]}
        print(stem, manifest[stem])
    (out / "requests.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
