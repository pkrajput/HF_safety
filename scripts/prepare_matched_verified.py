"""Download unchanged checkpoints using official hashes; never send HF tokens to mirrors."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import matched_tuning_pilot as pilot

def prepare(out,key,links_file,cache):
    import requests
    out=Path(out);m=pilot.verify(out)
    lock_path=pilot.ROOT/'configs/matched_download_integrity.json'
    locks=json.loads(lock_path.read_text());links=json.loads(Path(links_file).read_text())
    cfg=m['models'][key];donor_key=pilot.PAIR_TEMPLATE[key]
    destination=out/key/'prepared.json'
    if destination.exists():return
    assert locks[key]['repository']==cfg['repository'] and locks[key]['revision']==cfg['revision']
    journal=out/key/'download_verification';journal.mkdir(parents=True,exist_ok=True)
    def file_digest(path,metadata):
        h=hashlib.sha256() if 'lfs' in metadata else hashlib.sha1()
        if 'lfs' not in metadata:h.update(b'blob '+str(path.stat().st_size).encode()+b'\0')
        with path.open('rb') as f:
            for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
        return h.hexdigest()
    def download(model_key,metadata):
        name=metadata['rfilename'];lock=locks[model_key]
        dest=Path(cache)/model_key/lock['revision']/name;dest.parent.mkdir(parents=True,exist_ok=True)
        expected=metadata['lfs']['sha256'] if 'lfs' in metadata else metadata['blobId']
        log=journal/(model_key+'--'+name+'.json');start=time.monotonic()
        if dest.exists() and dest.stat().st_size==metadata['size'] and file_digest(dest,metadata)==expected:return
        saved=pilot.ROOT/'configs/matched_metadata'/model_key/name
        zipped=saved.with_suffix(saved.suffix+'.gz')
        partial=dest.with_suffix(dest.suffix+'.partial')
        route='metadata_via_github' if saved.exists() or zipped.exists() else ('authorized_official_cdn' if model_key.startswith('llama') else 'public_mirror_no_credentials')
        pilot.write(log,{'file':name,'route':route,'status':'downloading','expected_hash':expected})
        try:
            if saved.exists():partial.write_bytes(saved.read_bytes())
            elif zipped.exists():partial.write_bytes(gzip.decompress(zipped.read_bytes()))
            else:
                url=(links[model_key][name] if model_key.startswith('llama') else
                     'https://hf-mirror.com/'+lock['repository']+'/resolve/'+lock['revision']+'/'+name)
                if metadata['size'] > 128*1024*1024:
                    # The node limits individual streams. Resume bounded byte ranges,
                    # then verify the entire original weight SHA-256 before loading.
                    chunks=dest.parent/('.'+name+'.chunks');chunks.mkdir(exist_ok=True)
                    chunk_size=64*1024*1024
                    ranges=[(i,start,min(start+chunk_size,metadata['size'])-1)
                            for i,start in enumerate(range(0,metadata['size'],chunk_size))]
                    def part(spec):
                        i,start,end=spec;target=chunks/str(i);expected_size=end-start+1
                        if target.exists() and target.stat().st_size==expected_size:return target
                        for attempt in range(3):
                            try:
                                tmp=target.with_suffix('.partial')
                                offset=tmp.stat().st_size if tmp.exists() else 0
                                if offset==expected_size:tmp.replace(target);return target
                                if offset>expected_size:raise ValueError('oversized_partial_range')
                                request_start=start+offset;began=time.monotonic()
                                with requests.get(url,headers={'Range':f'bytes={request_start}-{end}'},timeout=(20,45),stream=True) as response:
                                    response.raise_for_status()
                                    if response.status_code!=206 or not response.headers.get('Content-Range','').startswith(f'bytes {request_start}-{end}/'):
                                        raise ValueError('server_did_not_honor_range')
                                    with tmp.open('ab') as f:
                                        for block in response.iter_content(1024*1024):
                                            f.write(block)
                                            if time.monotonic()-began>120:raise TimeoutError('refresh_slow_stream')
                                    if tmp.stat().st_size!=expected_size:raise ValueError('short_range')
                                    tmp.replace(target);return target
                            except Exception:
                                if attempt==2:raise
                                time.sleep(2**attempt)
                    with ThreadPoolExecutor(max_workers=8) as pool:parts=list(pool.map(part,ranges))
                    with partial.open('wb') as f:
                        for part_path in parts:
                            with part_path.open('rb') as src:
                                for block in iter(lambda:src.read(8*1024*1024),b''):f.write(block)
                else:
                    with requests.get(url,timeout=(20,90),stream=True) as response:
                        response.raise_for_status()
                        with partial.open('wb') as f:
                            for block in response.iter_content(8*1024*1024):f.write(block)
            if partial.stat().st_size!=metadata['size']:raise ValueError('size_mismatch')
            actual=file_digest(partial,metadata)
            if actual!=expected:raise ValueError('hash_mismatch')
            partial.replace(dest)
            chunks=dest.parent/('.'+name+'.chunks')
            if chunks.exists():
                import shutil
                shutil.rmtree(chunks)
            pilot.write(log,{'file':name,'route':route,'status':'verified','hash':actual,'bytes':metadata['size'],'elapsed_s':time.monotonic()-start})
            print(json.dumps({'model':model_key,'file':name,'verified':True,'bytes':metadata['size']}),flush=True)
        except Exception as error:
            pilot.write(log,{'file':name,'route':route,'status':'failed','error_class':type(error).__name__})
            raise RuntimeError('Download failed for '+model_key+'/'+name+' ('+type(error).__name__+')') from None
    queue=[(key,x) for x in locks[key]['files']]
    if donor_key!=key:queue += [(donor_key,x) for x in locks[donor_key]['files'] if not x['rfilename'].endswith('.safetensors')]
    with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda x:download(*x),queue))
    path=Path(cache)/key/cfg['revision'];donor=m['template_models'][key]
    donor_path=Path(cache)/donor_key/donor['revision']
    record=dict(model=cfg,snapshot=str(path),template_model=donor,template_snapshot=str(donor_path),
                weight_files=[{'name':p.name,'bytes':p.stat().st_size} for p in path.glob('*.safetensors')],
                metadata_hashes={p.name:pilot.sha(p.read_bytes()) for p in path.iterdir() if p.suffix in ('.json','.model','.jinja')},
                download_provenance='Official API hashes independently pinned; every file verified; only download route changed.',
                download_lock_sha256=pilot.sha(lock_path.read_bytes()),download_script_sha256=pilot.sha(Path(__file__).read_bytes()))
    assert record['weight_files'];pilot.write(destination,record)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);p.add_argument('--model',required=True)
    p.add_argument('--links',default='/workspace/matched-download-links.json');p.add_argument('--cache',default='/workspace/verified-models')
    a=p.parse_args();prepare(a.out,a.model,a.links,a.cache)
