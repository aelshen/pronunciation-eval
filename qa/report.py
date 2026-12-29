"""Compile a portable calibration report. Human or model results cannot become simulated evidence."""
import argparse
import json
from pathlib import Path

from preval import ROOT
from preval.evidence import NAMES
from preval.io import as_json, read_lines, write

HERE=Path(__file__).parent
OUT=ROOT/"reports/qa"
ROLES={"methodical":"Waveform + playback", "autopilot":"Always approve",
       "alternating":"Alternating", "shortcut":"Waveform only"}


def simulation_rows(folder,key):
    """Only preserve measured playback and button choices from explicit simulations."""
    tasks={r["turn"]:r for r in key["tasks"]}
    rows=[]
    for role,title in ROLES.items():
        seen=set()
        for row in read_lines(folder/(role+".jsonl")):
            task=tasks.get(row["turn"])
            if not (task and row["source"]=="simulation" and row["rater"]==role
                    and row["version"]==key["version"] and row["transcript"]==task["script"]
                    and row["turn"] not in seen):
                raise ValueError("Expected an independent simulated export for "+role)
            seen.add(row["turn"])
            if {r["id"] for r in row["ratings"]} != set(NAMES):
                raise ValueError("Incomplete ratings")
            fields=("version","source","turn","mode","transcript","dropout","played_fraction")
            rows.append(dict({k:row[k] for k in fields},rater=title,
                             ratings=[dict(id=r["id"],answer=r["answer"]) for r in row["ratings"]]))
        if seen!=set(tasks):
            raise ValueError(f"Missing simulated submissions for {role}.")
    return rows


def compile_report(out,agents=None):
    key=json.loads((out/"key.json").read_text())
    path=out/"simulated.json"
    if agents:
        write(path,as_json(simulation_rows(agents,key)))
    rows=json.loads(path.read_text()) if path.is_file() else []
    if any(r["source"]!="simulation" or r["version"]!=key["version"] or r["rater"] not in ROLES.values()
           for r in rows):
        raise ValueError("Only verified simulation exports matching this calibration can be preloaded.")
    blob=json.dumps({**key,"names":NAMES,"demo":rows},ensure_ascii=False,separators=(",",":"))
    page=(HERE/"view.html").read_text().replace("<!--MEASURES-->",(HERE/"agreement.js").read_text()+"\n"+
              (HERE/"metrics.js").read_text()).replace("<!--DATA-->",blob.replace("<",r"\u003c"))
    write(out/"report.html",page)
    print("Portable calibration report", out/"report.html", "simulated records",len(rows))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=OUT)
    parser.add_argument("--simulations",type=Path)
    args=parser.parse_args()
    compile_report(args.out,args.simulations)
