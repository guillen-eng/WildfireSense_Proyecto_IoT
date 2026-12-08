import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from render_units import units
from cloud_scheduler import BASELINE_SHA

class UnitsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.repo = root / 'repo'; self.repo.mkdir()
        (self.repo / 'docker-compose.two-pc-cloud.yml').touch()
        self.baseline = root / 'forest.json'; self.baseline.touch()
        self.image = 'sha256:' + 'a'*64
    def test_render(self):
        with patch('render_units.digest', return_value=BASELINE_SHA):
            files=units(self.repo,self.baseline,self.image)
        service=files['wf-scheduler-operational.service']; timer=files['wf-scheduler-operational.timer']
        self.assertIn(str(self.repo),service)
        self.assertIn(self.image,service)
        self.assertIn('--receiver wf-iot-cloud-repro',service)
        self.assertIn('OnUnitInactiveSec=15min',timer)
        self.assertNotIn('--demo',service)
        self.assertNotIn('/home/jg',service)
    def test_reject_mutable_tag(self):
        with patch('render_units.digest', return_value=BASELINE_SHA), self.assertRaises(ValueError):
            units(self.repo,self.baseline,'trainer:latest')
    def test_reject_wrong_model(self):
        with patch('render_units.digest',return_value='bad'), self.assertRaises(ValueError):
            units(self.repo,self.baseline,self.image)

if __name__=='__main__': unittest.main()
