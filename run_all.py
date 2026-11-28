"""Reproduce tests and public evidence without overwriting one-shot sealed runs."""
from pathlib import Path
import os,subprocess,sys
ROOT=Path(__file__).resolve().parent;os.chdir(ROOT)
commands=[['scripts/fetch_official_kit.py'],['-m','unittest','discover','-s','tests','-q'],
          ['scripts/audit_protocol.py'],
          ['official_kit/evaluate.py','--agent','submission_agent.py','--log','outputs/reproduced_public_dev.jsonl']]
for args in commands:
    print('Running:', ' '.join(args),flush=True)
    subprocess.run([sys.executable,*args],check=True)
print('Sealed results are retained; see EVALUATION.md for explicit reproduction commands.')
