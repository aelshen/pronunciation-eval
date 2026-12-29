"""Contract checks only. No test vote is used in the benchmark reports."""
from pathlib import Path
import tempfile
import unittest

import numpy as np

from preval.gaps import longest_gap
from preval.io import as_lines
from preval.turns import import_annotations, paired_summary, pilot, REQUIRED


class GuidedReview(unittest.TestCase):
    def test_export_keeps_evidence_and_rejects_stale_duplicates(self):
        turns = {"one":dict(reserved=False,transcript="Lead on.",timing={"duration_ms":1000})}
        answers = [dict(id=k,answer="Yes") for k in REQUIRED] + [dict(id="2.2",answer="High")]
        entry=dict(mode="transcript_visible_unlimited_replay",source="human",version="v",turn="one",
                   rater="r",transcript="Lead on.",spans=[dict(id=1,start_seconds=0,end_seconds=.4)],ratings=answers)
        answers[0].update(answer="No",problems=[dict(words=[dict(index=0,text="Lead")],span_ids=[1],
                          spans_seconds=[[0,.4]],impact="minor",note="reading")])
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"download.jsonl"
            path.write_text(as_lines([entry]))
            self.assertEqual(import_annotations(path,turns,"v")["one"],[entry])
            with self.assertRaises(ValueError):
                import_annotations(path,turns,"other")
            for rows in ([entry,entry],[dict(entry,spans=[])],[dict(entry,transcript="Changed")]):
                path.write_text(as_lines(rows))
                with self.assertRaises(ValueError):
                    import_annotations(path,turns,"v")


class SignalAndMaterial(unittest.TestCase):
    def test_timing_comparison_uses_paired_differences_and_joint_passes(self):
        def arm(gap, passed):
            return dict(gap_ms=gap,word_screen=passed,sensitivity_ms={"-35":gap,"-45":gap})
        pairs=[]
        for a,b in [(arm(400,True),arm(390,True)),(arm(350,True),arm(50,False)),
                    (arm(120,False),arm(120,True))]:
            pairs.append({"arms":{"retained":a,"removed":b,"expanded_retained":b,"expanded_removed":a}})
        result=paired_summary(pairs)
        self.assertEqual(result["original"]["median_change_ms"],-10)
        self.assertEqual(result["expanded"]["median_change_ms"],10)
        self.assertEqual(result["original"]["both_pass"],1)
        self.assertEqual(result["original"]["shorter_and_both_pass"],1)
        self.assertEqual(result["expanded"]["shorter_and_both_pass"],0)

    def test_longest_gap_excludes_padding_and_ignores_gain(self):
        x=np.r_[np.zeros(1000),np.ones(40),np.zeros(250),np.ones(70),np.zeros(1100)]
        for audio in (x, x*.01, np.array([x,-x]).T):
            self.assertEqual(longest_gap(audio,1000),dict(start_ms=1040,gap_ms=250))
        self.assertEqual(longest_gap(np.ones(90),1000)["gap_ms"],0)
        for bad in (np.zeros(100),[0,1],np.full(100,np.nan)):
            with self.assertRaises(ValueError):
                longest_gap(bad,1000)

    def test_pilot_balances_and_reserves(self):
        turns={str(i):dict(category="name",group=group,system="model",reserved=reserved,word_screen=ok)
               for i,(group,reserved,ok) in enumerate([("word",False,True),("word",False,False),
                                                    ("reserved",True,False),("alternative",False,False)])}
        chosen=pilot(turns)
        self.assertEqual(sorted(turns[u]["group"] for u in chosen),["alternative","word"])
        for row in turns.values():
            row.pop("word_screen")
        self.assertEqual(pilot(turns),chosen)


if __name__=="__main__":
    unittest.main()
