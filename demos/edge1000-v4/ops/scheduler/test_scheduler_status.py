import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scheduler_status import publish, public_receipt, candidate
from cloud.scheduler_view import read_status

class StatusTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'CLOUD_SCHEDULER_STATUS_DIR':d}):
            p=Path(d)/'operational.json';publish(p,{'scope':'operational','phase':'completed'})
            self.assertEqual(read_status()['status']['phase'],'completed')
            publish(p,{'scope':'operational','phase':'checking_or_training'})
            self.assertEqual(read_status()['status']['phase'],'checking_or_training')
    def test_missing_bad_or_demo(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'CLOUD_SCHEDULER_STATUS_DIR':d}):
            p=Path(d)/'operational.json';self.assertFalse(read_status()['available'])
            for raw in ('{bad','[]','{"scope":"demo"}',' '*65537):
                p.write_text(raw);self.assertFalse(read_status()['available'])
    def test_receipt_minimization(self):
        r={'action':'train','snapshot':'secret','demo':False,'trainer_result':{'model_version':'rf-x'},'status':'candidate','at':'now'}
        self.assertNotIn('snapshot',public_receipt(r));self.assertNotIn('trainer_result',public_receipt(r));self.assertEqual(candidate(r)['version'],'rf-x');self.assertFalse(candidate(r)['promotion'])
    def test_skip_not_candidate(self):
        self.assertIsNone(candidate({'action':'skipped_no_new'}))
if __name__=='__main__':unittest.main()
