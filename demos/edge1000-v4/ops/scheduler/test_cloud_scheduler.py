import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from cloud_scheduler import decision, transition, effective_labels, snapshot_copy, fingerprint, atomic_json, read_state, validate_demo_policy

L = {str(i): ['correct' if i%2 else 'incorrect', 'fast_fire' if i%2 else 'normal', 'manual'] for i in range(10)}

class SchedulerPolicy(unittest.TestCase):
    def test_empty(self): self.assertEqual(decision({}, {}, 100)['action'], 'skipped_no_new')
    def test_insufficient(self): self.assertEqual(decision({}, {'0':L['0']}, 100)['action'], 'skipped_insufficient')
    def test_one_class(self): self.assertEqual(decision({}, {str(i):L['0'] for i in range(10)}, 100)['action'], 'skipped_insufficient')
    def test_enough(self): self.assertEqual(decision({}, L, 100)['action'], 'train')
    def test_candidate(self): self.assertEqual(decision(transition({}, L, 'candidate', 100), L, 100000)['action'], 'skipped_no_new')
    def test_rejected(self): self.assertEqual(transition({}, L, 'rejected', 100)['processed_labels'], L)
    def test_failures_do_not_consume(self):
        for status in ['no_data','error: ValueError','timeout']:
            s=transition({}, L, status, 100)
            self.assertNotIn('processed_labels',s)
            self.assertEqual(decision(s,L,101)['action'],'skipped_backoff')
            self.assertEqual(decision(s,L,1000)['action'],'train')
    def test_retry_limit(self):
        s={}
        for t in (100,2000,5000): s=transition(s,L,'no_data',t)
        self.assertEqual(decision(s,L,100000)['action'],'needs_attention')
    def test_modified_label(self):
        s=transition({},L,'candidate',100)
        changed=dict(L); changed['0']=['correct','slow_fire','manual']
        self.assertEqual(decision(s,changed,100000,min_new=1)['action'],'train')
    def test_removed_label(self):
        s=transition({},L,'candidate',100)
        changed=dict(L);del changed['0']
        self.assertEqual(decision(s,changed,100000)['action'],'needs_review_removed_labels')
    def test_cooldown(self):
        s=transition({},L,'candidate',100);more=dict(L, x=L['0'])
        self.assertEqual(decision(s,more,101,min_new=1)['action'],'skipped_cooldown')
    def test_fingerprint_order(self): self.assertEqual(fingerprint(L),fingerprint(dict(reversed(list(L.items())))))
    def test_state_atomic(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json';s=transition({},L,'candidate',100);atomic_json(p,s);self.assertEqual(read_state(p),s)
    def test_sqlite_snapshot_manual_precedence(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'source.sqlite'; dest=Path(d)/'snapshot.sqlite'
            with sqlite3.connect(src) as c:
                c.execute('CREATE TABLE labels(incident_id,label,true_class,source,created_at)')
                c.executemany('INSERT INTO labels VALUES(?,?,?,?,?)',[
                    ('a','correct','fast_fire','scenario','1'),('a','incorrect','dust','manual','2'),('b','correct','slow_fire','scenario','3')])
            snapshot_copy(src,dest)
            self.assertEqual(effective_labels(dest),{'a':['incorrect','dust','manual'],'b':['correct','slow_fire','scenario']})
            with sqlite3.connect(src) as c: c.execute("UPDATE labels SET created_at='99'")
            self.assertEqual(fingerprint(effective_labels(src)),fingerprint(effective_labels(dest)))
            with self.assertRaises(ValueError): snapshot_copy(src,dest)

class OfflineDemoPolicy(unittest.TestCase):
    def test_single_class_explicit_demo(self):
        labels = {str(i): ['correct','fast_fire','manual'] for i in range(3)}
        self.assertEqual(decision({},labels,100,min_new=3)['action'],'skipped_insufficient')
        self.assertEqual(decision({},labels,100,min_new=3,min_classes=1)['action'],'train')
    def test_single_class_requires_demo(self):
        with self.assertRaises(ValueError): validate_demo_policy(False, Path('c7.sqlite'), 1)
    def test_single_class_requires_offline_snapshot(self):
        with self.assertRaises(ValueError): validate_demo_policy(True, None, 1)
    def test_offline_demo_permitted(self):
        validate_demo_policy(True, Path('c7.sqlite'), 1)
        validate_demo_policy(False, None, 2)
    def test_completed_demo_not_repeated(self):
        labels = {str(i): ['correct','fast_fire','manual'] for i in range(3)}
        state = transition({}, labels, 'candidate', 100)
        self.assertEqual(decision(state, labels, 101, min_new=3, cooldown=0, min_classes=1)['action'], 'skipped_no_new')

class ArchiveTrainer(unittest.TestCase):
    def test_pinned_image_and_isolation(self):
        from cloud_scheduler import trainer_command
        img='sha256:'+'a'*64
        cmd=trainer_command(img, Path('/base/forest.json'), Path('/input.sqlite'), Path('/out'), 'wf-job')
        for key,value in [('--network','none'),('--cpus','1'),('--memory','3g'),('--memory-swap','3g'),('--pull','never')]:
            self.assertEqual(cmd[cmd.index(key)+1],value)
        self.assertIn(img,cmd)
        self.assertIn('type=bind,source=/base/forest.json,target=/app/models/forest.json,readonly',cmd)
        self.assertIn('type=bind,source=/input.sqlite,target=/input/cloud.sqlite,readonly',cmd)
        self.assertNotIn('--privileged',cmd)
    def test_mutable_image_rejected(self):
        from cloud_scheduler import trainer_command
        with self.assertRaises(ValueError):
            trainer_command('trainer:latest','base','snap','out','job')
    def test_live_demo_rejected_even_with_two_classes(self):
        with self.assertRaises(ValueError): validate_demo_policy(True, None, 2)

class TrainerExecution(unittest.TestCase):
    def test_run_trainer_invokes_subprocess_and_reads_receipt(self):
        import os
        import sys
        from unittest.mock import patch
        from cloud_scheduler import run_trainer
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            output = root / 'out'; output.mkdir()
            fake = root / 'docker'
            fake.write_text('#!' + sys.executable + '\n' +
                "import json, pathlib, sys\n"
                "assert sys.argv[1:3] == ['run', '--rm']\n"
                "mount = next(x for x in sys.argv if x.startswith('type=bind,source=') and x.endswith(',target=/exchange'))\n"
                "out = pathlib.Path(mount.split('source=',1)[1].split(',target=',1)[0]) / 'retrain-fake'\n"
                "out.mkdir()\n"
                "(out / 'result.json').write_text(json.dumps({'result': {'result': 'candidate'}}))\n"
                "print('fake trainer ran')\n")
            fake.chmod(0o700)
            with patch.dict(os.environ, {'PATH': str(root) + os.pathsep + os.environ.get('PATH','')}):
                report = run_trainer(root, root/'forest.json', root/'input.sqlite', output,
                                     'wf-test', 'sha256:'+'a'*64, 10)
            self.assertEqual(report['result']['result'], 'candidate')
            self.assertIn('fake trainer ran', (output/'trainer.log').read_text())

    def test_run_trainer_missing_receipt_fails(self):
        from unittest.mock import patch
        from cloud_scheduler import run_trainer
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            with patch('cloud_scheduler.command') as launch:
                with self.assertRaisesRegex(RuntimeError, 'exactly one'):
                    run_trainer(root, root/'forest.json', root/'input.sqlite', root,
                                'wf-test', 'sha256:'+'a'*64, 10)
                launch.assert_called_once()

if __name__=='__main__': unittest.main()
