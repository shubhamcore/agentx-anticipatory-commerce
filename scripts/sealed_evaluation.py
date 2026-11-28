"""Freeze and evaluate a separate externally authored set without retuning."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from v3_stress import evaluate_cases

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def source_hashes():
    paths=[ROOT/'submission_agent.py',*sorted((ROOT/'agentx').glob('*.py'))]
    if (ROOT/'models').exists():paths+=sorted((ROOT/'models').glob('*.json'))
    return {p.relative_to(ROOT).as_posix():digest(p) for p in paths}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['freeze','evaluate']);ap.add_argument('--data',type=Path,required=True);ap.add_argument('--name',required=True);args=ap.parse_args()
    folder=ROOT/'experiments'/'v3';folder.mkdir(parents=True,exist_ok=True)
    lock=folder/f'{args.name}_freeze.json';output=ROOT/'outputs'/f'{args.name}.json'
    if args.action=='freeze':
        if lock.exists():raise SystemExit('Refusing to overwrite existing freeze')
        lock.write_text(json.dumps({'source':source_hashes(),'test_sha256':digest(args.data),'protocol':'Independent model-agent author blind to implementation; test results not used for parser tuning.'},indent=2),encoding='utf8')
        print('Source/model and sealed data hashes frozen, without reading test contents.');return
    frozen=json.loads(lock.read_text())
    if source_hashes()!=frozen['source'] or digest(args.data)!=frozen['test_sha256']:raise SystemExit('Source/model or data changed after freeze')
    if output.exists():raise SystemExit('Existing one-shot evaluation preserved')
    cases=[json.loads(l) for l in args.data.read_text(encoding='utf8').splitlines() if l.strip()]
    summary,results=evaluate_cases(cases);summary['provenance']=frozen
    summary['answerable_n']=sum(not c['expect_abstain'] for c in cases)
    summary['answerable_accuracy']=sum(r['correct'] for c,r in zip(cases,results) if not c['expect_abstain'])/max(1,summary['answerable_n'])
    summary['abstention_required_n']=sum(c['expect_abstain'] for c in cases)
    summary['abstention_accuracy']=sum(r['correct'] for c,r in zip(cases,results) if c['expect_abstain'])/max(1,summary['abstention_required_n'])
    output.write_text(json.dumps(summary,indent=2),encoding='utf8')
    (ROOT/'outputs'/f'{args.name}_predictions.jsonl').write_text('\n'.join(json.dumps(r) for r in results)+'\n',encoding='utf8')
    (ROOT/'outputs'/f'{args.name}_failures.jsonl').write_text('\n'.join(json.dumps({'request':c,'result':r},ensure_ascii=False) for c,r in zip(cases,results) if not r['correct'] or r['wrong_commits'])+'\n',encoding='utf8')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('by_tag','provenance')},indent=2))

if __name__=='__main__':main()
