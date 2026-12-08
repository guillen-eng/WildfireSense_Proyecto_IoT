"""Additional archive acceptance tests. Run with the patched repository on PYTHONPATH."""
import json
import sqlite3
import unittest
from datetime import datetime, timezone
from cloud import readings as rd, labels as lb

BASE = 1784124000000

def payload(seq, ts, batch=None):
    return json.dumps(dict(batch_id=batch or f'b-{seq}', run_id='archive-test', readings=[dict(
        id='node_0001', boot_id='boot', seq=seq, ts=ts, kind='periodic',
        values={'PM2.5': 55, 'PM10': 90, 'temperature': 30, 'humidity': 35})])).encode()

def iso(ts):
    return datetime.fromtimestamp(ts / 1000, timezone.utc).isoformat()

class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        rd.create_tables(self.db)
    def tearDown(self):
        self.db.close()
    def count(self, table):
        return self.db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
    def ingest_pair(self):
        rd.ingest_batch(self.db, payload(1, BASE), window_s=6*3600)
        rd.ingest_batch(self.db, payload(2, BASE+7*3600*1000), window_s=6*3600)
    def test_expired_evidence_preserved(self):
        self.ingest_pair()
        self.assertEqual(self.count('readings'), 1)
        self.assertEqual(self.count('training_evidence'), 2)
    def test_duplicate_and_replay(self):
        self.ingest_pair()
        rd.ingest_batch(self.db, payload(1, BASE, 'replay'), window_s=6*3600)
        rd.ingest_batch(self.db, payload(2, BASE+7*3600*1000, 'duplicate'))
        self.assertEqual(self.count('training_evidence'), 2)
        self.assertEqual(self.count('readings'), 1)
    def test_existing_readings_backfilled(self):
        self.db.execute('DROP TABLE training_evidence')
        row = rd.parse_batch(payload(1, BASE))[2][0]
        self.db.execute('INSERT INTO readings VALUES (?,?,?,?,?,?,?,?,?,?,?)', row)
        rd.create_tables(self.db)
        rd.create_tables(self.db)
        self.assertEqual(self.count('training_evidence'), 1)
    def test_review_after_expiry(self):
        self.ingest_pair()
        incident = dict(incident_id='old-incident',run_id='archive-test',last_seen=iso(BASE),
                        timeline=[dict(node='node_0001',first_alarm=iso(BASE))])
        self.assertEqual(list(lb.training_rows(self.db,[incident])), [])
        lb.set_label(self.db,'old-incident','correct','fast_fire','manual')
        out = list(lb.training_rows(self.db,[incident]))
        # The second observation is beyond the incident margin.
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]['class'], 'fast_fire')
        self.assertEqual(out[0]['message']['seq'], 1)
    def test_transaction_rollback(self):
        self.db.commit()
        self.db.execute('BEGIN')
        rd.ingest_batch(self.db,payload(1,BASE))
        self.db.rollback()
        self.assertEqual(self.count('readings'),0)
        self.assertEqual(self.count('training_evidence'),0)

if __name__ == '__main__':
    unittest.main(verbosity=2)
