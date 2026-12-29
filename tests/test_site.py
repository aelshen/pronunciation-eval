"""Keep local walkthroughs usable and separate from the public site."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from preval import webguides
from tools import build_site


class Site(unittest.TestCase):
    def test_spec_links_from_the_dataset_and_private_notes(self):
        with TemporaryDirectory() as d, patch.object(webguides, "ROOT", Path(d).resolve()):
            root = webguides.ROOT
            (root / "data/collection").mkdir(parents=True)
            (root / "data/collection/README.md").write_text("")
            (root / "README.md").write_text("")
            (root / "data/DATASET.md").write_text(
                "## From findings to the next delivery\n"
                "[Inputs](#driver-speech-is-a-separate-evaluation)\n"
                "## Driver speech is a separate evaluation\n"
            )
            (root / "START_HERE.md").write_text("## Guide\n[Private shortcut](#spec/input)")
            data = {"systems": [], "learning": {}, "reviewers": ["reviewer"]}
            private, enabled = webguides.build(root / "reports/private", "", data)
            self.assertTrue(enabled)
            self.assertIn('href="#spec/input">Inputs</a>', private)
            self.assertIn('href="#spec/input">Private shortcut</a>', private)
            public, enabled = webguides.build(root / "reports/demo", "", data)
            self.assertFalse(enabled)
            self.assertNotIn("Private shortcut", public)

    def test_site_rejects_saved_calibration_even_without_model_reviews(self):
        with TemporaryDirectory() as d, patch.object(build_site, "ROOT", Path(d).resolve()):
            root = build_site.ROOT
            for name in build_site.PUBLIC:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).touch()
            summary = {"annotations": 0, "reviewers": [], "review_digest": None}
            packet = json.dumps({"data": summary, "savedCalibration": [{}]})
            (root / "reports/demo/summary.json").write_text(json.dumps(summary))
            (root / "reports/demo/report.html").write_text(
                f'<script id="evidence" type="application/json">{packet}</script>')
            with self.assertRaisesRegex(ValueError, "no saved ratings"):
                build_site.build(root / "site")
            self.assertFalse((root / "site").exists())
