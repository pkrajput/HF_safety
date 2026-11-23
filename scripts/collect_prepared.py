"""Explicit PAID collection of a fresh manifest prepared with handoff.py.

Uses the frozen adapter, one bounded process, and no automatic retry. POSIX only.
"""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from local_prime.client import dump, stamp
from handoff import BATCHES, check_source

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve()
    launch = json.loads((out/'launch.json').read_text())
    m = json.loads((out/'manifest.json').read_text()); check_source(m)
    assert launch['module'] in {v[1] for v in BATCHES.values()}
    if (out/'collection_started.json').exists():
        raise RuntimeError('Already started; do not retry unknown-cost requests.')
    seconds = launch['seconds']; start = time.time()
    dump(out/'collection_started.json', {'started': stamp()})
    dump(out/'job.json', {'status': 'running', 'started': stamp(), 'deadline_epoch': start+seconds})
    child = subprocess.Popen([sys.executable, '-u', '-m', launch['module'], 'collect', '--out', str(out)], cwd=ROOT, start_new_session=True)
    try:
        rc = child.wait(timeout=seconds+30)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        os.killpg(child.pid, signal.SIGTERM)
        try: child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL); child.wait()
        rc = 124
    # Process is finished. Preserve absent responses as missing and book their
    # full reserved ceiling, rather than interpreting them as completed trials.
    b = json.loads((out/'budget.json').read_text())
    for row in b['requests'].values():
        if row['status'] in ('pending', 'unknown_cost_error', 'unknown_cost_response'):
            v = row.get('reserved_usd', 0)
            row.update(prior_status=row['status'], status='settled_missing', actual_cost_usd=None,
                       cost_usd=v, cost_kind='reserved_ceiling_actual_cost_unknown', settled=stamp())
            b['charged_usd'] += v; b['reserved_usd'] = max(0, b['reserved_usd']-v)
    dump(out/'budget.json', b)
    for f in (out/'runs').glob('*/result.json'):
        r = json.loads(f.read_text())
        if r['status'] == 'running':
            r.update(status='collection_stopped', error_type='CollectorEnded', finished=stamp()); dump(f, r)
    dump(out/'collection_finished.json', {'finished': stamp(), 'returncode': rc, 'note': 'Collection ended; manual history audit still required.'})
    raise SystemExit(rc)

if __name__ == '__main__': main()
