"""Publish bounded, read-only status for the Cloud dashboard (host side)."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def publish(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        json.dump(data, f, indent=2, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    try:
        temp.chmod(0o644)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def public_receipt(r):
    # Deliberately omit paths, label IDs, raw evidence and private logs.
    return {k: r[k] for k in ('at','cycle','action','status','effective_labels','new_or_modified','classes','policy','promotion','demo','execute') if k in r}


def candidate(r):
    if r.get('status') not in ('candidate','rejected'):
        return None
    return {'version':r.get('trainer_result',{}).get('model_version'), 'status':r['status'], 'at':r['at'], 'promotion':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--state-dir', type=Path, required=True)
    p.add_argument('--status-dir', type=Path, required=True)
    p.add_argument('--repo', required=True)
    p.add_argument('--baseline', required=True)
    p.add_argument('--receiver', required=True)
    p.add_argument('--trainer-image', required=True)
    a=p.parse_args()
    status_path=a.status_dir/'operational.json'
    old=load(status_path) if status_path.exists() else {}
    state={'scope':'operational','interval_seconds':900,'phase':'checking_or_training','updated_at':now(), 'last_check':old.get('last_check'), 'last_candidate':old.get('last_candidate')}
    publish(status_path,state)
    before=set(a.state_dir.glob('cycle-*/receipt.json'))
    cmd=[sys.executable,str(Path(__file__).with_name('cloud_scheduler.py')),'--repo',a.repo,'--baseline',a.baseline,'--state-dir',str(a.state_dir),'--receiver',a.receiver,'--trainer-image',a.trainer_image,'--execute']
    rc=1
    try:
        rc=subprocess.run(cmd, check=False).returncode
        new=set(a.state_dir.glob('cycle-*/receipt.json'))-before
        if len(new)==1:
            r=load(new.pop())
            if r.get('demo') is not False or r.get('execute') is not True:
                raise ValueError('unexpected receipt scope')
            state['last_check']=public_receipt(r)
            if candidate(r): state['last_candidate']=candidate(r)
            state['phase']='completed' if rc==0 else 'error'
        else:
            state['phase']='no_receipt' if rc==0 else 'error'
            state['last_check']=None
    except Exception as exc:
        print(type(exc).__name__, str(exc), file=sys.stderr)
        state['phase']='error'
        state['last_check']=None
        rc=1
    finally:
        state.update(updated_at=now(),exit_code=rc)
        publish(status_path,state)
    return rc

if __name__=='__main__':
    raise SystemExit(main())
