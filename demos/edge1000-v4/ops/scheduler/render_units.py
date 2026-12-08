"""Render portable systemd units for the validated, dedicated two-PC deployment.
Does not install units, start Docker, or enable timers.
"""
import argparse
import re
from pathlib import Path
from cloud_scheduler import BASELINE_SHA, digest


def units(repo, baseline, image):
    repo, baseline = Path(repo).resolve(), Path(baseline).resolve()
    for path in (repo, baseline):
        if not re.fullmatch(r'/[A-Za-z0-9_./-]+', str(path)):
            raise ValueError('Use absolute Linux paths without spaces or special characters')
    if not (repo / 'docker-compose.two-pc-cloud.yml').is_file():
        raise ValueError('Expected the demos/edge1000-v4 repository directory')
    if baseline.name != 'forest.json' or baseline == (repo / 'models/forest.json').resolve():
        raise ValueError('Use a separate frozen forest.json copy')
    if not baseline.is_file() or digest(baseline) != BASELINE_SHA:
        raise ValueError('Frozen model hash mismatch')
    if not re.fullmatch(r'sha256:[a-f0-9]{64}', image):
        raise ValueError('Expected the full local Docker image ID')
    service = f'''[Unit]
Description=WildfireSense REPRO operational retraining eligibility check
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
User=root
UMask=0077
TimeoutStartSec=7600
ExecStart=/usr/bin/python3 /opt/wildfiresense-scheduler/scheduler_status.py --repo {repo} --baseline {baseline} --state-dir /var/lib/wildfiresense-scheduler-operational --status-dir /var/lib/wildfiresense-cloud-status --receiver wf-iot-cloud-repro --trainer-image {image}
'''
    timer = '''[Unit]
Description=WildfireSense periodic eligibility check (15 minutes after completion)

[Timer]
OnActiveSec=5s
OnUnitInactiveSec=15min
AccuracySec=1s
Unit=wf-scheduler-operational.service

[Install]
WantedBy=timers.target
'''
    return {'wf-scheduler-operational.service': service, 'wf-scheduler-operational.timer': timer}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', required=True)
    p.add_argument('--baseline', required=True)
    p.add_argument('--trainer-image', required=True)
    p.add_argument('--out-dir', required=True, type=Path)
    a = p.parse_args()
    files = units(a.repo, a.baseline, a.trainer_image)
    a.out_dir.mkdir(parents=True, exist_ok=True)
    if any((a.out_dir / name).exists() for name in files):
        p.error('Output unit already exists; choose a fresh directory')
    for name, content in files.items():
        with (a.out_dir / name).open('x') as f:
            f.write(content)
    print('Units rendered; nothing installed or started:', a.out_dir)

if __name__ == '__main__':
    main()
