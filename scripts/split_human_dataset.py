"""Split reviewed, self-reported human records by author; do not run a model."""
import argparse,hashlib,json
from pathlib import Path
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--input',type=Path,required=True)
    ap.add_argument('--sealed-authors',required=True);ap.add_argument('--validation-authors',default='')
    ap.add_argument('--out',type=Path,default=Path('human_private/split'));a=ap.parse_args()
    sealed=set(filter(None,a.sealed_authors.split(',')));validation=set(filter(None,a.validation_authors.split(',')))
    if sealed&validation:raise SystemExit('Author cohorts overlap')
    rows=[json.loads(l) for l in a.input.read_text(encoding='utf8').splitlines() if l.strip()]
    groups={'development':[],'calibration_validation':[],'sealed_test':[]}
    for row in rows:
        if row.get('provenance')!='self_reported_human' or not row.get('human_authored') or row.get('ai_assisted') is not False or row.get('label_reviewed') is not True:
            raise SystemExit('Every row needs no-AI attestation and second-person label review')
        name='sealed_test' if row['author_id'] in sealed else 'calibration_validation' if row['author_id'] in validation else 'development'
        groups[name].append(row)
    if not groups['sealed_test']:raise SystemExit('No sealed-test authors found')
    texts=[r['text'].strip().casefold() for r in rows]
    if len(set(texts))!=len(texts):raise SystemExit('Duplicate utterances require coordinator review')
    a.out.mkdir(parents=True,exist_ok=True);manifest={}
    for name,group in groups.items():
        path=a.out/(name+'.jsonl')
        if path.exists():raise SystemExit('Refusing to overwrite an existing split')
        path.write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in group)+'\n',encoding='utf8')
        manifest[name]={'requests':len(group),'authors':sorted({r['author_id'] for r in group}),
                        'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (a.out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    print('Wrote author-disjoint private splits. No predictions were run; keep sealed_test.jsonl unopened until source/model freeze.')
if __name__=='__main__':main()
