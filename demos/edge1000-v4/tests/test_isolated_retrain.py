"""Offline training snapshot: no training dependencies or live mutations for no_data."""
import tempfile
import unittest
from pathlib import Path
from cloud.app import AlertStore
from cloud.retrain import Retrainer
from edge.model import ROOT
from lab.isolated_retrain import run, sha, snapshot


class IsolatedRetrainTests(unittest.TestCase):
    def test_no_data_preserves_originals(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root / "source.sqlite"
            model = ROOT / "models/forest.json"
            store = AlertStore(source)
            Retrainer(store, root / "original_work", model)
            before = sha(source), sha(model)
            result = run(source, model, root / "out")
            self.assertEqual(result["result"]["result"], "no_data")
            self.assertEqual((sha(source), sha(model)), before)
            self.assertEqual(sha(Path(result["output"]) / "forest.json"), before[1])
            self.assertTrue((Path(result["output"]) / "result.json").is_file())

    def test_snapshot_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d) / "source.sqlite"
            AlertStore(source)
            with self.assertRaises(ValueError):
                snapshot(source, source)
            target = Path(d) / "copy.sqlite"
            snapshot(source, target)
            with self.assertRaises(ValueError):
                snapshot(source, target)
