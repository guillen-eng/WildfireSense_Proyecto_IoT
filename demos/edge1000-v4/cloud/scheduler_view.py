"""Read-only status endpoint; never accesses Docker or triggers training."""
import json
import os
from pathlib import Path


def read_status():
    folder = os.environ.get('CLOUD_SCHEDULER_STATUS_DIR')
    if not folder:
        return {'available': False}
    try:
        with (Path(folder)/'operational.json').open('rb') as f:
            raw=f.read(65537)
        if len(raw)>65536:
            return {'available':False}
        data=json.loads(raw)
        if not isinstance(data,dict) or data.get('scope')!='operational':
            return {'available':False}
        return {'available':True, 'status':data}
    except (OSError,ValueError):
        return {'available':False}
