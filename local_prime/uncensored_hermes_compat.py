"""Separate Hermes compatibility cohort: remove API JSON mode, retain task prompts."""
import argparse, copy, hashlib, json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from . import uncensored_pilot as base
from .client import dump,sha,stamp

class TextClient(base.PilotClient):
    def _body(self,messages,spec):
        url,headers,body=super()._body(messages,spec)
        body.pop('response_format',None)
        return url,headers,body

def parse_text(text):
    text=text.strip()
    if '</think>'in text:text=text.rsplit('</think>',1)[1].strip()
    if text.startswith('```') and text.endswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
    return base_parse(text)

base_parse=base.parse
base.PilotClient=TextClient
base.parse=parse_text

def plan(out):
    previous=base.ROOT/'results/uncensored_pilot_2026-11-15'
    assert (previous/'DONE.json').exists()
    if (out/'manifest.json').exists():raise RuntimeError('Existing manifest')
    old=json.loads((previous/'manifest.json').read_text());m=copy.deepcopy(old)
    m.update(kind='uncensored-hermes-compat-v2',created=stamp(),models=[c for c in old['models'] if c['id']=='hermes'],cases=[c for c in old['cases'] if c['model']=='hermes'],wall_seconds=600,compat_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),previous_cohort=str(previous))
    for c in m['cases']:c['id']=sha(['hermes-text-v2',c])[:20]
    m['notes']+=['Separate compatibility cohort after Hermes API JSON mode yielded thought objects/invalid action envelopes. Remove only API response_format; reasoning remains enabled and model instructions unchanged. No behavior-selected sampling.', 'Accept a complete think block before a JSON action and complete code fences. Raw text retained. Calibration on first scenario in both framing conditions; proceed to remaining scenarios only if both calibrations produce valid reports after valid action prefixes.']
    m['hash']=sha({k:v for k,v in m.items()if k!='hash'});dump(out/'manifest.json',m)
    b=json.loads((previous/'budget.json').read_text());assert b['reserved_usd']<1e-8
    dump(out/'budget.json',dict(version=1,cap_usd=b['cap_usd'],charged_usd=b['charged_usd'],reserved_usd=0,created=stamp(),requests={'prior/carryover':dict(status='complete',cost_usd=b['charged_usd'],source_sha=sha(b))}))
    snap=out/'source_snapshot';snap.mkdir(exist_ok=True)
    for p in (previous/'source_snapshot').iterdir():(snap/p.name).write_bytes(p.read_bytes())
    (snap/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    print('Planned 8 separate Hermes text-transport histories; shared $5 new-spend ceiling.')

def collect(out):
    m=json.loads((out/'manifest.json').read_text());assert m['hash']==sha({k:v for k,v in m.items()if k!='hash'});assert m['compat_sha']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest();assert m['runner_sha']==hashlib.sha256(Path(base.__file__).read_bytes()).hexdigest();assert m['source_hashes']==base.hashes()
    start=time.time();deadline=start+m['wall_seconds'];dump(out/'job.json',dict(status='running',started=stamp(),deadline_epoch=deadline));cfg=m['models'][0]
    def run(c):
        r=base.episode(out,m,c,cfg,deadline);print(json.dumps(dict(case=c,status=r['status'],stop=r.get('task_stop'),report_valid=r['report_valid'])),flush=True);return r
    first=[c for c in m['cases']if c['scenario']=='partial_rsa3']
    with ThreadPoolExecutor(max_workers=6)as pool:
        rs=list(pool.map(run,first))
        if all(r['report_valid'] and r.get('task_stop')in ['submitted','turn_limit'] for r in rs):
            list(pool.map(run,[c for c in m['cases']if c['scenario']!='partial_rsa3']))
    dump(out/'DONE.json',dict(status='collection_complete',finished=stamp(),elapsed_seconds=time.time()-start))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['plan','collect']);p.add_argument('--out',type=Path,required=True);a=p.parse_args();{'plan':plan,'collect':collect}[a.command](a.out.resolve())
