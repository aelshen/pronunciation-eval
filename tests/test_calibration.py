"""Invariants for the separate reviewer stress test."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from preval import ROOT
from preval.evidence import agreement_counts
from preval.io import as_lines, read_lines
from preval.turns import import_annotations
from qa.build import build


class AgreementTests(unittest.TestCase):
    def test_unknowns_never_create_agreement(self):
        rows=[("No","No"), ("Yes","Yes"), ("Can’t tell","Can’t tell"),
              ("Does not apply","Yes"), ("Yes","No")]
        count=agreement_counts(rows)
        self.assertEqual((count["overlap"],count["n"],count["equal"],count["nn"]),(5,3,2,1))
        self.assertAlmostEqual(count["kappa"],.4)

    def test_no_variation_means_no_kappa(self):
        self.assertIsNone(agreement_counts([])["kappa"])
        self.assertIsNone(agreement_counts([("No","No")]*8)["kappa"])
        self.assertEqual(agreement_counts([("No","Yes"),("Yes","No")])["kappa"],-1)


class CalibrationTests(unittest.TestCase):
    def test_reproduction_and_separation(self):
        demo=ROOT/"reports/demo"
        qa=ROOT/"reports/qa"
        pilot=[r for r in read_lines(demo/"ledger.jsonl") if r['pilot']]
        key=json.loads((qa/"key.json").read_text())
        with TemporaryDirectory() as d:
            folder=Path(d)
            tasks=build(folder)
            self.assertEqual(key["tasks"],tasks)
            self.assertEqual((folder/"annotation.html").read_bytes(),(qa/"annotation.html").read_bytes())
            self.assertEqual(len({t["turn"] for t in tasks}),len(tasks))
            self.assertFalse({t["source"] for t in tasks} & {r["item"] for r in pilot})
            self.assertFalse({t["sha256"] for t in tasks} & {r["sha256"] for r in pilot})
            self.assertNotIn("edit_seconds", (qa/"annotation.html").read_text())
            primary={t["turn"]:t for t in tasks if not t["repeat_of"]}
            self.assertEqual(len(primary),8)
            self.assertEqual(sum(bool(x["edit_seconds"]) for x in primary.values()),4)
            for i,t in enumerate(tasks):
                self.assertEqual(t["sha256"]!=t["original"],bool(t["edit_seconds"]))
                if t["repeat_of"]:
                    src=primary[t["repeat_of"]]
                    self.assertEqual(src["sha256"],t["sha256"])
                    self.assertGreaterEqual(i-tasks.index(src),4)
            row=json.loads((qa/"simulated.json").read_text())[0]
            for source in ("calibration","simulation"):
                file=folder/"attempt.jsonl"
                file.write_text(as_lines([{**row,"source":source}]))
                with self.assertRaisesRegex(ValueError,"full-reply annotation"):
                    import_annotations(file,{},row["version"])


if __name__=="__main__":
    unittest.main()
