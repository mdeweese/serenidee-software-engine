#!/usr/bin/env python3
"""Bounded Model Center status probe. Read-only; no downloads or restarts."""
from pathlib import Path
from datetime import datetime, timezone
import json, subprocess, os

def run(cmd):
    try:
        p=subprocess.run(cmd,shell=True,text=True,capture_output=True,timeout=5)
        return p.returncode,p.stdout.strip(),p.stderr.strip()
    except Exception as e: return 99,"",str(e)
now=datetime.now(timezone.utc).isoformat()
rc,ps,err=run("ps auxww")
active=[l for l in ps.splitlines() if any(x in l.lower() for x in ('huggingface','hf download','ollama pull','aria2','wget','model download')) and 'status_probe' not in l]
rc2,ollama,err2=run("/usr/local/bin/ollama list")
plan=Path('[PATH]')
result={'schema':'model-center-status.v1','checked_at':now,'mode':'read_only','download_processes':active,'ollama_server':any('/usr/local/bin/ollama serve' in l for l in ps.splitlines()),'ollama_list':ollama.splitlines(),'plan_exists':plan.exists(),'plan_phase_1_authorized':False,'status':'not_started','reason':'No download process found; execution plan is still draft/awaiting approval.'}
if active: result['status']='active'
print(json.dumps(result,indent=2))
