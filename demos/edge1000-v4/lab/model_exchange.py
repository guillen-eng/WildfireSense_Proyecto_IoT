"""Manual Cloud-to-Edge model exchange over authenticated SSH/SCP.
No network calls, no automatic promotion, no changes to the running Gateway.
"""
import argparse
import base64
import hashlib
import json
import re
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from lab.promote import promote, validate_candidate

MAX_MODEL = 2 * 1024 * 1024
MAX_BUNDLE = 3 * 1024 * 1024
SCHEMA = 'model-exchange-v1'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check_sha(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value):
        raise ValueError('Invalid SHA256')
    return value


def check_version(value):
    if not isinstance(value, str) or not re.fullmatch(r'rf-[0-9a-f]{12}', value):
        raise ValueError('Invalid version')
    return value


def read_bounded(path, limit):
    with path.open('rb') as f:
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('Artifact too large')
    return raw


def registry(db):
    with closing(sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True)) as conn:
        rows = conn.execute("SELECT version,metrics_json FROM models WHERE status='active'").fetchall()
    if len(rows) != 1:
        raise ValueError('Expected exactly one active Cloud model')
    version, metrics = rows[0]
    return check_version(version), json.loads(metrics or 'null')


def export(model, db, base_sha, base_version, demo=False):
    check_sha(base_sha); check_version(base_version)
    active = registry(db)
    raw = read_bounded(model, MAX_MODEL)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'candidate.json'; p.write_bytes(raw)
        forest = validate_candidate(p)
        if forest.version != active[0] or registry(db) != active:
            raise ValueError('Cloud registry/model mismatch or concurrent update')
        obj = json.loads(raw)
        if 'exchange_demo' in obj:
            raise ValueError('Demo model cannot be exported as active')
        if demo:
            if digest(raw) != base_sha or forest.version != base_version:
                raise ValueError('Demo requires identical Cloud and Edge baseline')
            obj.pop('version')
            obj['exchange_demo'] = 'identical trees; isolated transport test only'
            encoded = json.dumps(obj, separators=(',', ':')).encode()
            obj['version'] = 'rf-' + digest(encoded)[:12]
            raw = json.dumps(obj, separators=(',', ':')).encode()
            p.write_bytes(raw)
            forest = validate_candidate(p)
        elif digest(raw) != base_sha:
            metrics = active[1] or {}
            scenarios = metrics.get('scenarios') or {}
            if (metrics.get('approved') is not True or scenarios.get('skipped')
                    or type(scenarios.get('total')) is not int or scenarios['total'] < 1
                    or scenarios.get('passed') != scenarios['total']):
                raise ValueError('Changed active model lacks recorded gate and scenario approval')
        if len(raw) > MAX_MODEL:
            raise ValueError('Artifact too large')
    return dict(schema=SCHEMA, mode='demo' if demo else 'active', base_sha256=base_sha,
                base_version=base_version, model_sha256=digest(raw), model_version=forest.version,
                model_bytes=len(raw), payload=base64.b64encode(raw).decode('ascii'))


def decode(bundle, mode):
    obj = json.loads(read_bounded(bundle, MAX_BUNDLE))
    if obj['schema'] != SCHEMA or obj['mode'] != mode:
        raise ValueError('Schema or mode mismatch')
    check_version(obj['base_version']); check_version(obj['model_version'])
    check_sha(obj['base_sha256']); check_sha(obj['model_sha256'])
    raw = base64.b64decode(obj['payload'], validate=True)
    if len(raw) > MAX_MODEL or len(raw) != obj['model_bytes'] or digest(raw) != obj['model_sha256']:
        raise ValueError('Model bytes or SHA256 mismatch')
    if ('exchange_demo' in json.loads(raw)) != (mode == 'demo'):
        raise ValueError('Demo marker mismatch')
    return obj, raw


def check_model(path, sha, version):
    if digest(read_bounded(path, MAX_MODEL)) != sha:
        raise ValueError('Unexpected local SHA256')
    model = validate_candidate(path)
    if model.version != version:
        raise ValueError('Unexpected local model version')
    return model


def target_guard(target, mode):
    wanted = 'demo-forest.json' if mode == 'demo' else 'forest.json'
    if target.name != wanted or target.is_symlink():
        raise ValueError('Wrong target filename or symlink')


def apply(bundle, target, mode):
    target_guard(target, mode)
    obj, raw = decode(bundle, mode)
    old = check_model(target, obj['base_sha256'], obj['base_version'])
    backup = target.with_name(f'forest.{old.version}.json')
    if backup.exists():
        check_model(backup, obj['base_sha256'], old.version)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'candidate.json'; p.write_bytes(raw)
        proposed = check_model(p, obj['model_sha256'], obj['model_version'])
        if mode == 'demo' and proposed.trees != old.trees:
            raise ValueError('Demo must preserve all trees')
        if obj['model_sha256'] != obj['base_sha256']:
            promote(p, target)
            try:
                check_model(target, obj['model_sha256'], obj['model_version'])
                check_model(backup, obj['base_sha256'], obj['base_version'])
            except Exception:
                # Preserve exact known-good bytes even if target validation failed.
                import os
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
                    f.write(backup.read_bytes()); temp = Path(f.name)
                try:
                    os.chmod(temp, 0o644); os.replace(temp, target)
                finally:
                    temp.unlink(missing_ok=True)
                raise
    return dict(result='validated_and_installed', mode=mode, version=obj['model_version'],
                sha256=obj['model_sha256'], previous=old.version, restart_required=(mode == 'active'))


def rollback(bundle, target, mode):
    target_guard(target, mode)
    obj, _ = decode(bundle, mode)
    check_model(target, obj['model_sha256'], obj['model_version'])
    if obj['model_sha256'] != obj['base_sha256']:
        previous = target.with_name(f"forest.{obj['base_version']}.json")
        check_model(previous, obj['base_sha256'], obj['base_version'])
        promote(previous, target)
    check_model(target, obj['base_sha256'], obj['base_version'])
    return dict(result='restored', mode=mode, version=obj['base_version'], sha256=obj['base_sha256'],
                restart_required=(mode == 'active'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action', required=True)
    e = sub.add_parser('export')
    e.add_argument('--model', type=Path, required=True); e.add_argument('--db', type=Path, required=True)
    e.add_argument('--base-sha', required=True); e.add_argument('--base-version', required=True)
    e.add_argument('--demo', action='store_true')
    for name in ('apply', 'rollback'):
        a = sub.add_parser(name); a.add_argument('--bundle', type=Path, required=True)
        a.add_argument('--target', type=Path, required=True); a.add_argument('--mode', choices=('demo', 'active'), default='active')
    a = p.parse_args()
    if a.action == 'export':
        result = export(a.model, a.db, a.base_sha, a.base_version, a.demo)
    else:
        result = (apply if a.action == 'apply' else rollback)(a.bundle, a.target, a.mode)
    print(json.dumps(result, separators=(',', ':')))


if __name__ == '__main__':
    main()
