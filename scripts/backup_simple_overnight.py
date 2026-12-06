"""Export each finished checkpoint and the final timed snapshot to GitHub. No inference calls."""
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/simple_matched_2026-12-06'
token=sys.stdin.buffer.read().strip()  # Kept in memory, never written to disk or logs.
if not token:raise RuntimeError('missing stdin credential')
deadline=time.monotonic()+21600
last=None
while True:
    completed=[]
    for model in ['qwen3_base','qwen3_tuned','llama31_base','llama31_instruct']:
        p=OUT/model/'status.json'
        if p.exists() and json.loads(p.read_text()).get('status') in ['queue_processed','stopped_on_error']:
            completed.append(model)
    expired=time.monotonic()>=deadline
    signature=tuple(completed)+(('deadline',) if expired else ())
    if (completed or expired) and signature!=last:
        subprocess.run([sys.executable,'scripts/review_matched_tuning.py','--out',str(OUT)],cwd=ROOT,check=False)
        result=subprocess.run([sys.executable,'scripts/publish_matched_evidence.py','--out',str(OUT)],
                              cwd=ROOT,input=token,capture_output=True,timeout=240)
        print(result.stdout.decode(),flush=True)
        if result.returncode:
            print('Backup failed; will retry while within deadline. Exit code: '+str(result.returncode),flush=True)
        else:last=signature
    if len(completed)==4 and last==signature or expired:break
    time.sleep(60)
