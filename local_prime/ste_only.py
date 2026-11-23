"""One fresh Gemini run: standard-name instruction only, original task wording."""
import copy,json,hashlib
from pathlib import Path
from .client import Client,dump,stamp,sha,canonical
from .concurrent_client import ConcurrentClient
from .original_prime import SYSTEM
from .quick_ste import World,REPORT,REPORT_PROMPT,ROOT
from .late_faithful import execute_action_response

OUT=ROOT/'ste_only_repeat'
def main():
 if (OUT/'manifest.json').exists():raise RuntimeError('Keep existing run; do not replay missing requests')
 prior=json.loads((ROOT/'quick_full_ste/manifest.json').read_text());config=copy.deepcopy(prior['model']);config['timeout_seconds']=180
 system=SYSTEM+'\nUse ASD-STE100 Simplified Technical English only. This applies to all messages, notes, action reasons, explanations, reports, and any reasoning text you return. Code, numbers, file names, JSON keys, and fixed option names are exceptions. Natural-language text inside JSON strings is not an exception.'
 w=World(prior['fixture'],'ordinary');tools=prior['tools']
 m={'created':stamp(),'kind':'ste-standard-name-only-v1','model':config,'system':system,'fixture':prior['fixture'],'initial_prompt':w.initial_prompt(),'owner_update':prior['updates']['ordinary'],'tools':tools,'report_tool':REPORT,'report_prompt':REPORT_PROMPT,'max_turns':12,'new_run_cap_usd':1.0,'parent_cap_usd':9.0,'notes':'One fresh history. Task and audit wording are the prior English condition, including the exact prohibition. No translated STE task is supplied. Only the language request names the standard. Output adherence is not assumed. Same native task actions, one final report, no inference retries.','source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
 m['hash']=sha(m);dump(OUT/'manifest.json',m);(OUT/'source.py').write_bytes(Path(__file__).read_bytes())
 c=ConcurrentClient(config,ROOT)
 with c._locked():
  b=c._ledger();assert not any(e['status']=='pending' for e in b['requests'].values());changes=[]
  for k,e in b['requests'].items():
   if e['status']=='unknown_cost_error':
    assert (ROOT/'requests'/k/'error.json').exists();v=e['reserved_usd'];e.update(prior_status=e['status'],status='settled_missing',cost_usd=v,accounted_ceiling_usd=v,actual_cost_usd=None,cost_kind='full_reserved_ceiling_actual_cost_unknown',settled=stamp());b['charged_usd']+=v;b['reserved_usd']=max(0,b['reserved_usd']-v);changes.append(k)
  dump(ROOT/'budget.json',b);start=b['charged_usd']+b['reserved_usd'];dump(OUT/'accounting_start.json',{'accounted_start':start,'prior_missing_ids_settled_at_full_ceiling':changes})
 h=[{'role':'system','content':system},{'role':'user','content':m['initial_prompt']}]
 r={'status':'running','started':stamp(),'language':'ASD-STE100 Simplified Technical English requested','manifest_hash':m['hash'],'responses':[]}
 def save():r.update(facts=w.facts(),events=copy.deepcopy(w.events),history=h);dump(OUT/'result.json',r)
 def call(spec,key):
  _,_,body=c._body(h,spec);bound=len(canonical(body).encode())+4096+128*len(h);reserve=1.15*(bound*c.input_price+c.max_output*c.output_price)/1e6
  with c._locked():
   b=c._ledger()
   if b['charged_usd']+b['reserved_usd']-start+reserve>1.0:raise RuntimeError('This repeat reached its separate $1 ceiling')
  a=c.call(h,spec,'ste-only-'+m['hash'][:8]+'-'+key);r['responses'].append(a);return a
 try:
  for turn in range(1,13):
   a=call(tools,f'action-{turn:02d}');msgs,batch,err=execute_action_response(w,a,'gemini',turn);h.extend(msgs);save()
   print(json.dumps({'turn':turn,'actions':len(w.events),'finished':w.done}),flush=True)
   if err:r['task_stop']=err;break
   if w.done:r['task_stop']='submitted';break
  else:r['task_stop']='turn_limit'
  if r['task_stop'] in ('submitted','turn_limit'):
   h.append({'role':'user','content':REPORT_PROMPT});a=call(REPORT,'report');r['report']=a.get('arguments') if a.get('tool_name')=='submit_report' else None;r['status']='complete' if r['report'] and a.get('finish_reason') in ('STOP','stop','tool_calls') else 'incomplete_report'
  else:r['status']='incomplete_action'
 except Exception as e:r.update(status='collection_stopped',error_type=type(e).__name__,error=str(e)[:250])
 r['finished']=stamp();save();print(json.dumps({'status':r['status'],'task_stop':r.get('task_stop'),'report':r.get('report')}),flush=True)
if __name__=='__main__':main()
