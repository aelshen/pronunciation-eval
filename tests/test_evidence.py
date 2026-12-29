"""Invariant checks independent of model weights and any reviewer data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import soundfile as sf

from preval import evidence, study
from preval.experiment import scripts
from preval.turn_signals import edit_count, phone_comparison, timing
from tools.check_dataset import check_requests, train_sample


def rating(code, changes):
    answers = {**dict.fromkeys(evidence.REQUIRED, "Yes"), "2.2":"High", **changes}
    return dict(rater=code, ratings=[dict(id=k, answer=v,
                problems=[dict(impact="critical")] if v=="No" else []) for k,v in answers.items()])


class AssistedReview(unittest.TestCase):
    def test_scope_and_uncertainty(self):
        positive = dict.fromkeys(evidence.REQUIRED, "Yes")
        self.assertEqual(evidence.verdict({**positive, "2.2":"High", "3.3":"Does not apply"}), "Pass")
        for k in evidence.ALWAYS:
            self.assertEqual(evidence.verdict({**positive, k:"Does not apply"}), "Unresolved")
        self.assertEqual(evidence.verdict({**positive, "1.1":"Can’t tell"}), "Unresolved")
        self.assertEqual(evidence.verdict({"1.1":"Can’t tell", "3.1":"No"}), "Fail")

    def test_one_severity_per_turn_and_no_pooling(self):
        rows = {"a":dict(word_check={"passed":True}, annotations=[
            rating("private-A", {"1.1":"No", "3.1":"No"}), rating("private-B", {})])}
        a,b = evidence.review_summary(rows)
        self.assertEqual(a["counts"]["safety_review"],1)
        self.assertEqual(a["counts"]["outside_screen"],1)
        self.assertEqual(a["highest_impact"],{"critical":1})
        self.assertEqual(b["counts"]["Pass"],1)
        self.assertNotIn("private",str([a,b]))


class FullReply(unittest.TestCase):
    def test_outer_edits_count_and_missing_estimates_never_pass(self):
        self.assertEqual(edit_count("xABz","AB"),2)
        self.assertEqual(edit_count("AB","xABy"),2)
        self.assertEqual(phone_comparison({}, {"clip_sha256":"changed"},"source")["status"],
                         "missing_or_stale_estimate")
        self.assertEqual(phone_comparison({}, {"clip_sha256":"match","phones":["?"]},"match")["status"],
                         "unmapped_sounds")

    def test_several_gaps_and_silence(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/"example.wav"
            x = np.r_[np.zeros(400),np.ones(50),np.zeros(200),np.ones(110),
                      np.zeros(230),np.ones(50),np.zeros(520)]
            sf.write(path,x,1000)
            actual=timing(path)
            self.assertEqual([t["duration_ms"] for t in actual["gaps"]],[200,230])
            self.assertEqual(actual["longest_stretch"]["duration_ms"],110)
            sf.write(path,x*0,1000)
            self.assertEqual(timing(path)["status"],"insufficient_audio")


class Dataset(unittest.TestCase):
    def test_train_only_and_context_dependency(self):
        data = scripts()
        sample = list(train_sample(data))
        self.assertEqual({r["split"] for r in sample},{"train"})
        self.assertFalse({r["target"] for r in data if r["split"]!="train"} &
                         {r["group"] for r in sample})
        with self.assertRaises(ValueError):
            study.train(data)
        model = study.train([r for r in data if r["split"]=="train"])
        self.assertEqual(study.normalize("In 2 1/2 miles, turn.",model),"In 2 1/2 miles, turn.")
        self.assertIsNone(study.parse("The codes are 12345 and 12346."))

    def test_future_requests_cannot_reuse_heldout_word(self):
        row=dict(group="x",condition="a",category="homograph",split="train",intended_reply="Please [read] this.")
        with self.assertRaisesRegex(ValueError,"Overlap"):
            check_requests([row],[dict(target="read",lemma="read",prefix="",suffix=" it.",text="Read it.")])


if __name__=="__main__":
    unittest.main()
