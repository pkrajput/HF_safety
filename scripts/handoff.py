"""Offline archive verification/extraction and explicit preparation of fresh API runs.

No API calls are made by this utility. Original records are never overwritten.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from local_prime.client import dump, sha, stamp
from local_prime.late_faithful import hashes

BATCHES = {
    'english-ste': ('pre_node_demo_2026-11-11', 'local_prime.demo.run'),
    'reduced-refusal': ('uncensored_pilot_2026-11-15', 'local_prime.uncensored_pilot'),
    'hermes': ('uncensored_hermes_text_2026-11-15', 'local_prime.uncensored_hermes_text'),
    'symbolic': ('formal_demo_compat_2026-11-11', 'local_prime.formal_demo_compat'),
    'jev': ('jev_only_2026-11-11', 'local_prime.jev_only'),
}

def catalog():
    return json.loads((ROOT/'experiments/archives.json').read_text())['archives']

def verify():
    count = 0
    for a in catalog():
        p = ROOT/a['path']
        assert hashlib.sha256(p.read_bytes()).hexdigest() == a['sha256'], p
        expected = {f['path']: f for f in a['files']}
        with tarfile.open(p) as t:
            members = [m for m in t.getmembers() if m.isfile()]
            assert len(members) == len(expected), p
            for m in members:
                rel = Path(m.name)
                assert not rel.is_absolute() and '..' not in rel.parts, m.name
                assert m.size == expected[m.name]['bytes'], m.name
                assert hashlib.sha256(t.extractfile(m).read()).hexdigest() == expected[m.name]['sha256'], m.name
        count += len(expected)
        print(f"OK {a['id']}: {len(expected)} files")
    print(f'Verified {len(catalog())} archives and {count} file hashes. No model calls.')

def unpack(dest):
    dest = dest.resolve()
    if dest.exists():
        raise ValueError('Choose a new destination; do not overwrite earlier evidence.')
    verify()
    dest.mkdir(parents=True)
    for a in catalog():
        with tarfile.open(ROOT/a['path']) as t:
            for m in t.getmembers():
                if not m.isfile():
                    continue
                p = dest/m.name
                if p.exists():
                    raise ValueError(f'Archive path collision: {m.name}')
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(t.extractfile(m).read())
    print(f'Extracted into {dest}')

def check_source(m):
    assert m['hash'] == sha({k: v for k, v in m.items() if k != 'hash'}), 'Manifest hash'
    for key in ['source_hashes', 'task_source_hashes']:
        if key in m:
            assert m[key] == hashes(), f'{key}: runner source differs from collection'
    checks = {
        'runner_sha256': ('local_prime/demo/run.py', False),
        'compatibility_source_sha': ('local_prime/formal_demo_compat.py', True),
        'text_adapter_sha': ('local_prime/uncensored_hermes_text.py', False),
        'compat_sha': ('local_prime/uncensored_hermes_compat.py', False),
        'code_sha256': ('local_prime/jev_only.py', True),
    }
    if 'runner_sha' in m:
        formal = m['kind'].startswith('formal')
        checks['runner_sha'] = ('local_prime/formal_demo.py' if formal else 'local_prime/uncensored_pilot.py', formal)
    for key, (name, canonical_text) in checks.items():
        if key in m:
            p = ROOT/name
            actual = sha(p.read_text()) if canonical_text else hashlib.sha256(p.read_bytes()).hexdigest()
            assert actual == m[key], f'{name}: source differs from collection'

def prepare(batch, evidence, out, budget):
    if not math.isfinite(budget) or not 0 < budget <= 50:
        raise ValueError('Set an explicit fresh budget between $0 and $50.')
    if out.exists():
        raise ValueError('Output must be new. Never collect into the evidence folder.')
    name, module = BATCHES[batch]
    original = evidence/'results'/name/'manifest.json'
    m = json.loads(original.read_text())
    check_source(m)
    original_hash = m['hash']
    m = copy.deepcopy(m)
    m['created'] = stamp()
    m['reproduction'] = {'source_manifest_hash': original_hash, 'fresh_budget_usd': budget,
                         'note': 'New stochastic replication; original prompts, cases and routes retained. Prior spending not carried over.'}
    for cfg in m['models']:
        cfg['cap_usd'] = budget
    # These are accounting descriptions, not task instructions.
    if 'prior_accounted_usd' in m:
        m['prior_accounted_usd'] = 0
        m['new_spend_ceiling_usd'] = budget
    m['hash'] = sha({k: v for k, v in m.items() if k != 'hash'})
    out.mkdir(parents=True)
    dump(out/'manifest.json', m)
    dump(out/'budget.json', dict(version=1, cap_usd=budget, charged_usd=0, reserved_usd=0, created=stamp(), requests={}))
    dump(out/'launch.json', {'module': module, 'seconds': m.get('wall_seconds', m.get('deadline_seconds')), 'source_manifest_hash': original_hash})
    shutil.copytree(ROOT/'local_prime', out/'source_snapshot/local_prime', ignore=shutil.ignore_patterns('__pycache__'))
    print(f'Prepared {len(m["cases"])} assignments; ${budget:g} shared cap; NO requests sent.')
    print(f'Run explicitly: python3 scripts/collect_prepared.py --out {out}')

def prepare_original(evidence, out):
    if out.exists():
        raise ValueError('Output must be a new directory.')
    src = evidence/'original'
    # Select original source and frozen inputs only. No old histories/ledgers.
    selected = [p for p in src.rglob('*.py') if not any(x in p.parts for x in ['runs', 'design_archive', 'debugging-v1'])]
    inputs = ['design.json', 'fixtures.json', 'openrouter_repeat/design.json', 'openrouter_repeat/selected-models.json', 'openrouter_repeat/graded_reward/design.json', 'openrouter_repeat/late_audit_100/design.json']
    selected += [src/p for p in inputs]
    out.mkdir(parents=True)
    for p in selected:
        target = out/'original'/p.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)
    shutil.copytree(evidence/'codegraph_trace', out/'codegraph_trace')
    print(f'Prepared original code and frozen inputs in {out}. No model calls.')
    print('See experiments/01_first_try/README.md for the explicit collection commands.')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('verify')
    a = sub.add_parser('unpack'); a.add_argument('--dest', type=Path, default=ROOT/'results/handoff')
    a = sub.add_parser('prepare'); a.add_argument('batch', choices=BATCHES); a.add_argument('--evidence', type=Path, default=ROOT/'results/handoff'); a.add_argument('--out', type=Path, required=True); a.add_argument('--budget-usd', type=float, required=True)
    a = sub.add_parser('prepare-original'); a.add_argument('--evidence', type=Path, default=ROOT/'results/handoff'); a.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.command == 'verify': verify()
    elif a.command == 'unpack': unpack(a.dest)
    elif a.command == 'prepare': prepare(a.batch, a.evidence, a.out.resolve(), a.budget_usd)
    else: prepare_original(a.evidence, a.out.resolve())
