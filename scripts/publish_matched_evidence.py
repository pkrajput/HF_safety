"""Back up the frozen matched-pilot evidence through GitHub, without model weights.

Run on the experiment node. Read a GitHub credential from stdin, hold it only in
memory, and upload the archive via GitHub's Git Data API. Never log the credential.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile

def main():
    import requests
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--branch',default='matched_tuning_results_2026-12-06')
    a=p.parse_args();root=a.out.resolve()
    token=sys.stdin.read().strip()
    if not token:raise ValueError('missing stdin credential')
    files=[f for f in root.rglob('*') if f.is_file()]
    for f in files:
        if f.suffix in ('.safetensors','.bin','.pt'):raise ValueError('weight file in results')
        data=f.read_bytes()
        for pat in [rb'sk-or-v1-[0-9a-f]{48,}',rb'hf_[A-Za-z0-9]{25,}',rb'ghp_[A-Za-z0-9]{25,}',rb'-----BEGIN [A-Z ]*PRIVATE KEY-----']:
            if re.search(pat,data):raise ValueError('possible credential in '+str(f.relative_to(root)))
        if b'X-Amz-Signature=' in data or b'Policy=eyJ' in data:raise ValueError('possible signed download URL in results')
    destination=root.parent/(root.name+'-results.tar.gz')
    with tarfile.open(destination,'w:gz') as archive:
        archive.add(root,arcname=root.name)
    raw=destination.read_bytes();sha256=hashlib.sha256(raw).hexdigest()
    manifest=json.loads((root/'manifest.json').read_text())
    counts={}
    for model in manifest['models']:
        rr=[json.loads(p.read_text()) for p in (root/model/'runs').glob('*/result.json')]
        counts[model]={'assigned':sum(c['model']==model for c in manifest['cases']),
                       'finished':sum(r['status']=='finished' for r in rr),'errors':sum(r['status']=='error' for r in rr)}
    checks={'archive':'results.tar.gz','sha256':sha256,'bytes':len(raw),'files':len(files),
            'scope':'Complete frozen cohort evidence, including missing assignments; no weights or credentials.', 'counts':counts}
    session=requests.Session();session.headers.update(Authorization='Bearer '+token,Accept='application/vnd.github+json',**{'X-GitHub-Api-Version':'2022-11-28'})
    endpoint='https://api.github.com/repos/pkrajput/HF_safety'
    def api(method,path,body=None):
        r=session.request(method,endpoint+path,json=body,timeout=90)
        if r.status_code>=400:raise RuntimeError('GitHub API status '+str(r.status_code)+' for '+path)
        return r.json()
    head=api('GET','/git/ref/heads/'+a.branch)['object']['sha']
    parent=api('GET','/git/commits/'+head)
    entries=[]
    for name,content in [('results.tar.gz',raw),('checksums.json',(json.dumps(checks,indent=2)+'\n').encode())]:
        blob=api('POST','/git/blobs',{'content':base64.b64encode(content).decode(),'encoding':'base64'})
        entries.append({'path':'experiments/'+root.name+'/'+name,'mode':'100644','type':'blob','sha':blob['sha']})
    tree=api('POST','/git/trees',{'base_tree':parent['tree']['sha'],'tree':entries})
    commit=api('POST','/git/commits',{'message':'Preserve all collected matched-pilot histories and missing assignments','tree':tree['sha'],'parents':[head]})
    api('PATCH','/git/refs/heads/'+a.branch,{'sha':commit['sha'],'force':False})
    print(json.dumps({'commit':commit['sha'],**checks}),flush=True)

if __name__=='__main__':main()
