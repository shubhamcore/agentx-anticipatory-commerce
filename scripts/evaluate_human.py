"""Freeze/evaluate reviewed human data privately; never generates requests."""
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def source_hashes():
    return {p.relative_to(ROOT).as_posix():digest(p) for p in
            [ROOT/'submission_agent.py',*sorted((ROOT/'agentx').glob('*.py')),*sorted((ROOT/'models').glob('*.json'))]}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['freeze','evaluate']);ap.add_argument('--data',required=True,type=Path)
    ap.add_argument('--out',type=Path,default=ROOT/'human_private/evaluation')
    ap.add_argument('--policy',choices=['confirmed','conservative'],default='confirmed');a=ap.parse_args()
    lock=a.out/'freeze.json';result=a.out/'results.json'
    if a.action=='freeze':
        a.out.mkdir(parents=True,exist_ok=True)
        frozen={'source':source_hashes(),'data_sha256':digest(a.data),'policy':a.policy,
                'provenance':'self-reported human/no-AI, second-person labels required at evaluation',
                'limitation':'The author/cohort independence and timing must also be audited by the coordinator.'}
        with lock.open('x',encoding='utf8') as f:json.dump(frozen,f,indent=2)
        print('Private source/model/data freeze recorded without parsing test requests.');return
    frozen=json.loads(lock.read_text(encoding='utf8'))
    if frozen['source']!=source_hashes() or frozen['data_sha256']!=digest(a.data) or frozen['policy']!=a.policy:
        raise SystemExit('Source, model, data or policy changed after freeze')
    if result.exists():raise SystemExit('Refusing to overwrite one-shot results')
    rows=[json.loads(l) for l in a.data.read_text(encoding='utf8').splitlines() if l.strip()]
    if not rows:raise SystemExit('No requests; human validation is still pending')
    for row in rows:
        if row.get('provenance')!='self_reported_human' or row.get('ai_assisted') is not False or row.get('human_authored') is not True or row.get('label_reviewed') is not True:
            raise SystemExit('All requests require authorship attestation and second-person label review')
    os.environ['AGENTX_POLICY']=a.policy
    sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
    from v3_stress import evaluate_cases
    summary,predictions=evaluate_cases(rows)
    summary.update(provenance=frozen,author_count=len({r['author_id'] for r in rows}),
                   authorship='self-reported, not automatically certified')
    for label,wanted in [('answerable',False),('abstention_required',True)]:
        chosen=[p for r,p in zip(rows,predictions) if r['expect_abstain']==wanted]
        summary[label]={'n':len(chosen),'accuracy':sum(p['correct'] for p in chosen)/len(chosen) if chosen else None}
    with result.open('x',encoding='utf8') as f:json.dump(summary,f,indent=2)
    with (a.out/'predictions.jsonl').open('x',encoding='utf8') as f:
        f.write('\n'.join(json.dumps(p) for p in predictions)+'\n')
    print('Saved private one-shot results. Publication requires each author\'s consent and privacy review.')
if __name__=='__main__':main()
