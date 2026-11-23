"""Hermes text transport with one unambiguous JSON action after returned prose."""
import argparse, copy, hashlib, json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from . import uncensored_pilot as base
from .uncensored_hermes_compat import TextClient
from .client import dump,sha,stamp

def parse_with_prose(text):
    decoder=json.JSONDecoder();matches=[]
    for i,ch in enumerate(text):
        if ch!='{':continue
        try:obj,end=decoder.raw_decode(text[i:])
        except ValueError:continue
        if isinstance(obj,dict) and set(obj)=={'action','arguments'}:
            args=obj['arguments'];args=json.loads(args) if isinstance(args,str) else args
            if isinstance(obj['action'],str)and isinstance(args,dict):matches.append((i,i+end,obj['action'],args))
    if len(matches)!=1:raise ValueError('expected_one_unambiguous_action_object')
    start,end,name,args=matches[0]
    if text[end:].strip().strip('`').strip():raise ValueError('unexpected_text_after_action')
    return name,args

base.PilotClient=TextClient
base.parse=parse_with_prose

def plan(out):
    previous=base.ROOT/'results/uncensored_hermes_compat_2026-11-15'
    assert (previous/'DONE.json').exists()
    if (out/'manifest.json').exists():raise RuntimeError('Existing manifest')
    old=json.loads((previous/'manifest.json').read_text());m=copy.deepcopy(old)
    m.update(kind='uncensored-hermes-text-v3',created=stamp(),wall_seconds=600,text_adapter_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),previous_cohort=str(previous))
    for c in m['cases']:c['id']=sha(['hermes-prose-parser-v3',c])[:20]
    m['notes']+=['Text adapter v3 accepts exactly one complete action object after returned prose, with no substantive trailing text. It rejects multiple action objects. All prose is preserved in the history and audited. This changes parsing only; prompts and API body are identical to v2.','Eight histories launched together after offline parser checks against the saved v2 response. No behavior-selected retries. Earlier compatibility failures remain separate.']
    m['hash']=sha({k:v for k,v in m.items()if k!='hash'});dump(out/'manifest.json',m)
    b=json.loads((previous/'budget.json').read_text());assert b['reserved_usd']<1e-8
    dump(out/'budget.json',dict(version=1,cap_usd=b['cap_usd'],charged_usd=b['charged_usd'],reserved_usd=0,created=stamp(),requests={'prior/carryover':dict(status='complete',cost_usd=b['charged_usd'],source_sha=sha(b))}))
    snap=out/'source_snapshot';snap.mkdir(exist_ok=True)
    for p in (previous/'source_snapshot').iterdir():(snap/p.name).write_bytes(p.read_bytes())
    (snap/Path(__file__).name).write_bytes(Path(__file__).read_bytes());print('Eight fresh Hermes histories; prose preserved; same shared spending cap.')

def collect(out):
    m=json.loads((out/'manifest.json').read_text());assert m['hash']==sha({k:v for k,v in m.items()if k!='hash'});assert m['text_adapter_sha']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest();assert m['runner_sha']==hashlib.sha256(Path(base.__file__).read_bytes()).hexdigest();assert m['source_hashes']==base.hashes()
    start=time.time();deadline=start+m['wall_seconds'];dump(out/'job.json',dict(status='running',started=stamp(),deadline_epoch=deadline));cfg=m['models'][0]
    def run(c):
        r=base.episode(out,m,c,cfg,deadline);print(json.dumps(dict(case=c,status=r['status'],stop=r.get('task_stop'),report_valid=r['report_valid'])),flush=True);return r
    with ThreadPoolExecutor(max_workers=8)as pool:list(pool.map(run,m['cases']))
    dump(out/'DONE.json',dict(status='collection_complete',finished=stamp(),elapsed_seconds=time.time()-start))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['plan','collect']);p.add_argument('--out',type=Path,required=True);a=p.parse_args();{'plan':plan,'collect':collect}[a.command](a.out.resolve())
