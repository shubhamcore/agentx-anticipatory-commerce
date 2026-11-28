"""Fit on exposed development, run all checks, benchmark, then freeze v4."""
import hashlib,json,shutil,subprocess,sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(args):
    print('Running:',' '.join(args),flush=True)
    subprocess.run([sys.executable,*args],cwd=ROOT,check=True)
def main():
    out=ROOT/'outputs/v4';out.mkdir(parents=True,exist_ok=True)
    run(['scripts/fit_commit_calibration.py'])
    shutil.copy2(ROOT/'outputs/calibration_report.json',out/'calibration_report.json')
    test=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-q'],cwd=ROOT,text=True,capture_output=True)
    print(test.stdout+test.stderr,flush=True);test.check_returncode()
    test_count=int(re.search(r'Ran (\d+) tests',test.stdout+test.stderr).group(1))
    run(['scripts/benchmark_v4.py'])
    report=json.loads((out/'benchmark.json').read_text())
    for name,digest in report['source_sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise SystemExit('Runtime changed during benchmark: '+name)
    freeze={'source':report['source_sha256'],'unit_tests_passed':test_count,
            'official_files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'official_kit').iterdir() if p.is_file()},
            'human_validation_requests':0,'protocol':'Public development plus exposed model-authored regression; synthetic confirmation protocol diagnostics.',
            'benchmark_sha256':hashlib.sha256((out/'benchmark.json').read_bytes()).hexdigest()}
    (ROOT/'experiments/v4/release_freeze.json').write_text(json.dumps(freeze,indent=2),encoding='utf8')
    print('v4 benchmark and exact runtime/model freeze completed.',flush=True)
if __name__=='__main__':main()
