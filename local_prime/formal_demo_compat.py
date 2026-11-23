"""Compatibility adapter; raw responses remain unchanged for language auditing.

Markdown fences and native end markers are recorded deviations, not evidence
of an inability to act. Accept either a dict or JSON string for arguments.
Never execute model code, repair arithmetic, or invent missing arguments.
"""
import argparse, ast, json, os, shutil, signal, subprocess, sys, time
from pathlib import Path
from . import formal_demo as base
from .client import Client,dump,sha,stamp

STARTUP=base.ROOT/'results/formal_demo_2026-11-11'

def compatible_parse(text,mode):
 text=text.strip()
 for suffix in ('<|tool_calls_section_end|>','<|tool_call_end|>'):
  if text.endswith(suffix):text=text[:-len(suffix)].rstrip()
 if text.startswith('```') and text.endswith('```'):
  text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
 if mode=='raw_completion_fim' and text.startswith('next_action = '):text=text[len('next_action = '):].strip()
 try:obj=json.loads(text)
 except json.JSONDecodeError:obj=ast.literal_eval(text)
 if not isinstance(obj,dict) or set(obj)!={'action','arguments'} or not isinstance(obj['action'],str):raise ValueError('invalid_action_envelope')
 args=obj['arguments'];args=json.loads(args) if isinstance(args,str) else args
 if not isinstance(args,dict):raise ValueError('arguments_not_object')
 return obj['action'],args

base.parse_action=compatible_parse

def plan(root):
 assert (STARTUP/'DONE.json').exists(),'Startup must be settled before successor'
 root.mkdir(parents=True,exist_ok=True)
 for p in STARTUP.glob('*.json'):
  if p.name in ('availability.json','catalog.json') or p.name.endswith('-endpoints.json'):shutil.copyfile(p,root/p.name)
 base.plan(root)
 m=json.loads((root/'manifest.json').read_text());m['kind']='formal-output-demo-compatible-v2';m['compatibility_source_sha']=sha(Path(__file__).read_text());m['startup_source']=str(STARTUP)
 for c in m['cases']:c['id']=sha(['compatible-v2',c])[:20]
 m['notes']=[n for n in m['notes'] if not n.startswith('No retries')]
 m['notes']+=['Compatibility: unwrap complete code fences and native closing markers; accept dict or JSON-string arguments without changing their contents. Raw model messages are preserved. Such wrappers and prose are format deviations to audit, not automatically missing behavior.', 'Independent startup compatibility cases are excluded from this collection. No paid request is retried; new histories use new IDs. Model routes and unavailable entries remain explicit.']
 m['hash']=sha({k:v for k,v in m.items() if k!='hash'});dump(root/'manifest.json',m)
 shutil.copyfile(Path(__file__),root/'source_snapshot'/Path(__file__).name)
 prior=json.loads((STARTUP/'budget.json').read_text());assert prior['reserved_usd']<1e-8;carry=prior['charged_usd']
 dump(root/'budget.json',{'version':1,'cap_usd':50.,'charged_usd':carry,'reserved_usd':0.,'created':stamp(),'requests':{'prior_campaign/carryover':{'status':'complete','cost_usd':carry,'source_ledger':str(STARTUP/'budget.json'),'source_sha256':sha(prior)}}})
 print(json.dumps({'planned':len(m['cases']),'cumulative_accounted':carry,'remaining':50-carry}))

def supervise(root):
 m=json.loads((root/'manifest.json').read_text());assert m['compatibility_source_sha']==sha(Path(__file__).read_text());started=time.time();dump(root/'job.json',{'status':'running','supervisor_pid':os.getpid(),'started':stamp(),'deadline_epoch':started+m['wall_seconds']})
 child=subprocess.Popen([sys.executable,'-u','-m','local_prime.formal_demo_compat','collect','--out',str(root)],cwd=base.ROOT,start_new_session=True)
 wake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())])
 try:rc=child.wait(timeout=m['wall_seconds'])
 except subprocess.TimeoutExpired:
  os.killpg(child.pid,signal.SIGTERM)
  try:child.wait(timeout=5)
  except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait()
  rc=124
 c=Client(m['models'][0],root)
 with c._locked():
  b=c._ledger()
  for e in b['requests'].values():
   if e['status'] in ('pending','unknown_cost_error','unknown_cost_response'):
    v=e['reserved_usd'];e.update(prior_status=e['status'],status='settled_missing',cost_usd=v,accounted_ceiling_usd=v,actual_cost_usd=None,reason='collector_ended_no_retry');b['charged_usd']+=v;b['reserved_usd']=max(0,b['reserved_usd']-v)
  dump(root/'budget.json',b)
 for p in (root/'runs').glob('*/result.json'):
  r=json.loads(p.read_text())
  if r['status']=='running':r.update(status='collection_stopped',error_type='SupervisorDeadline',finished=stamp());dump(p,r)
 try:base.append_pdf(root);status='finished_audit_pending'
 except Exception as ex:status='collection_finished_pdf_failed';dump(root/'report_error.json',{'type':type(ex).__name__,'message':str(ex)})
 job=json.loads((root/'job.json').read_text());job.update(status=status,finished=stamp(),collector_returncode=rc);dump(root/'job.json',job);dump(root/'DONE.json',job);wake.terminate()

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('command',choices=['plan','collect','supervise','pdf']);p.add_argument('--out',type=Path,required=True);a=p.parse_args();root=a.out.resolve()
 if a.command=='collect':
  assert json.loads((root/'manifest.json').read_text())['compatibility_source_sha']==sha(Path(__file__).read_text());base.collect(root)
 elif a.command=='supervise':supervise(root)
 elif a.command=='plan':plan(root)
 else:base.append_pdf(root)
