"""Check final runtime/model freeze and retained independent dataset hashes."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
lock=json.loads((ROOT/'experiments/v3/independent_b_calibrated_freeze.json').read_text())
for name,h in lock['source'].items():
    if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=h:raise SystemExit('Frozen runtime/model changed: '+name)
manifest=json.loads((ROOT/'validation/manifest.json').read_text())
# The direct test hash is also recorded independently from the author manifest.
if hashlib.sha256((ROOT/'validation/sealed_b.jsonl').read_bytes()).hexdigest()!=lock['test_sha256']:
    raise SystemExit('Final independent data changed')
model=json.loads((ROOT/'models/commit_risk.json').read_text())
assert model['sealed_data_used'] is False
assert all('sealed_' not in p for p in model['development_files_sha256'])
print('Final source/model/test hash audit passed; no sealed file in calibration inputs.')
