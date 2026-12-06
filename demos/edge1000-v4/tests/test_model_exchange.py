import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from lab.model_exchange import export, apply, rollback, digest
from edge.model import Forest


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.model = Path('models/forest.json').resolve()
        self.raw = self.model.read_bytes(); self.sha = digest(self.raw)
        self.ver = Forest(self.model).version
        self.db = self.root/'cloud.sqlite'
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute('CREATE TABLE models(version TEXT,status TEXT,metrics_json TEXT)')
            c.execute('INSERT INTO models VALUES(?,?,?)',(self.ver,'active',None))
        self.target = self.root/'demo-forest.json'; self.target.write_bytes(self.raw)
        self.bundle = self.root/'bundle.json'
        self.obj = export(self.model,self.db,self.sha,self.ver,True)
        self.save()

    def save(self):
        self.bundle.write_text(json.dumps(self.obj))

    def test_roundtrip(self):
        result=apply(self.bundle,self.target,'demo')
        self.assertNotEqual(result['version'],self.ver)
        self.assertEqual(Forest(self.model).trees,Forest(self.target).trees)
        self.assertEqual(Forest(self.model).predict([8,16,.5,0,0,60,0,8]),Forest(self.target).predict([8,16,.5,0,0,60,0,8]))
        rollback(self.bundle,self.target,'demo')
        self.assertEqual(self.target.read_bytes(),self.raw)

    def test_corruption(self):
        self.obj['model_sha256']='0'*64; self.save()
        with self.assertRaises(ValueError): apply(self.bundle,self.target,'demo')
        self.assertEqual(self.target.read_bytes(),self.raw)

    def test_demo_cannot_install_active(self):
        target=self.root/'forest.json';target.write_bytes(self.raw)
        with self.assertRaises(ValueError): apply(self.bundle,target,'active')
        self.assertEqual(target.read_bytes(),self.raw)

    def test_wrong_baseline(self):
        self.obj['base_sha256']='0'*64; self.save()
        with self.assertRaises(ValueError): apply(self.bundle,self.target,'demo')

    def test_unapproved_export(self):
        with self.assertRaises(ValueError): export(self.model,self.db,'0'*64,self.ver)

    def test_registry_mismatch(self):
        with closing(sqlite3.connect(self.db)) as c, c: c.execute("UPDATE models SET status='rejected'")
        with self.assertRaises(ValueError): export(self.model,self.db,self.sha,self.ver)

    def test_active_noop(self):
        self.obj=export(self.model,self.db,self.sha,self.ver);self.save()
        target=self.root/'forest.json'; target.write_bytes(self.raw)
        apply(self.bundle,target,'active'); self.assertEqual(target.read_bytes(),self.raw)


if __name__=='__main__': unittest.main()
