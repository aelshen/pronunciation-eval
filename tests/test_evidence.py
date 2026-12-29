"""Invariant checks independent of model weights and any reviewer data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
import soundfile as sf

from preval import ROOT, bank, dataset, evidence, study
from preval.experiment import scripts
from preval.io import as_lines, read_lines
from preval.turn_signals import edit_count, phone_comparison, timing
from tools.check_dataset import check_requests, protected_hashes, train_sample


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

    def test_report_keeps_only_linked_evidence_and_no_personal_text(self):
        record=rating("personal-code", {"1.1":"No","1.2":"No"})
        record["other"]="personal-notes"
        record["spans"]=[{"id":1,"start_seconds":.2,"end_seconds":.5},
                         {"id":2,"start_seconds":.8,"end_seconds":1.2}]
        for answer in record["ratings"]:
            if answer["answer"]=="No":
                answer["problems"][0].update(words=[dict(index=2,text="personal-text")],
                    spans_seconds=[[.2,.5]],note="personal-comment")
        a,=evidence.review_summary({"a":dict(word_check={"passed":True},annotations=[record])})
        row,=a["observations"]
        self.assertEqual(row["links"],[[.2,.5]])
        self.assertEqual(row["marked"],[2])
        self.assertEqual(row["decision"],"Fail")
        self.assertNotIn("personal-",str(a))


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
    def test_collection_numbers_follow_the_selected_recordings(self):
        items = {r["id"]:r for r in bank.load()}
        rows = read_lines(ROOT / "reports/demo/ledger.jsonl")
        one = {r["turn"]:r for r in rows if r["system"]=="kokoro"}
        plan = evidence.collection_signals(items, one, {})
        self.assertFalse(plan["reader"])
        self.assertTrue(all(g["split_decisions"]==0 for g in plan["groups"].values()))
        self.assertTrue(all(set(f)=={"kokoro"} for f in plan["local"].values()))
        units = [r for r in one.values() if items[r["item"]]["attrs"].get("type")=="unit"]
        self.assertEqual(plan["forms"]["unit"]["n"],len(units))
        self.assertEqual(plan["forms"]["unit"]["flags"].get("kokoro",0),
                         sum(not r["word_check"]["passed"] for r in units))
        both = evidence.collection_signals(items,{r["turn"]:r for r in rows},{})
        flags = [{r["item"] for r in rows if r["category"]=="borrowed" and
                  r["system"]==voice and not r["word_check"]["passed"]}
                 for voice in ("kokoro","supertonic-3")]
        self.assertEqual(both["groups"]["borrowed"]["split_decisions"], len(flags[0]^flags[1]))

    def test_recording_list_has_no_reference_fields(self):
        rows = list(dataset.prompts(bank.load()))
        self.assertEqual(rows, read_lines(dataset.PROMPTS))
        self.assertEqual(len({r["file"] for r in rows}), len(rows))
        self.assertTrue(all(set(r)=={"file","text","context"} and
                            set(r["context"]) <= {"region"} for r in rows))

    def test_export_rejects_heldout_row_even_if_relabeled(self):
        study_rows = scripts()
        train = dataset.verified_train(study_rows)
        inserted = next(r for r in study_rows if r["split"]=="challenge")
        extra = list(train_sample([dict(inserted, split="train")]))
        with TemporaryDirectory() as d:
            path = Path(d) / "sample.jsonl"
            path.write_text(as_lines(train+extra))
            with self.assertRaisesRegex(ValueError, "differs from the training split"):
                dataset.verified_train(study_rows, path)

    def test_candidates_are_pending_and_cannot_reuse_evaluation_audio(self):
        requests = dataset.requests()
        hashes = protected_hashes(ROOT / "reports")
        rows = dataset.verify_examples(requests, protected_hashes=hashes)
        self.assertEqual({r["category"] for r in rows}, set(bank.SCENARIO))
        for r in rows:
            focus = r["focus"]
            self.assertEqual(r["script"][focus["start"]:focus["end"]],focus["text"])
            self.assertFalse(r["approved_for_training"] or r["accepted_readings"] or r["human_reviews"])
        with self.assertRaisesRegex(ValueError, "evaluation audio"):
            dataset.verify_examples(requests, protected_hashes=hashes | {rows[0]["audio"]["sha256"]})

    def test_pair_cannot_be_split(self):
        rows = dataset.requests()
        pair = rows[0]["group"]
        i = next(i for i,r in enumerate(rows) if i and r["group"]==pair)
        rows[i] = dict(rows[i], split="dev" if rows[i]["split"]=="train" else "train")
        with self.assertRaisesRegex(ValueError, "Split leak"):
            check_requests(rows, [*bank.load(), *scripts()])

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
