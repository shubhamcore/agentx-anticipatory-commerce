"""Large generated development stress suite. Never a hidden-test claim."""
import csv,json,random,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'official_kit'))
import search
from submission_agent import Agent
from evaluate import Tools

def build():
    rows=search.load_catalogue();random.Random(58217).shuffle(rows);cases=[]
    for p in rows:
        if not p['size']:continue
        q=next((q for q in rows if all(q[k]==p[k] for k in ('category','colour','brand')) and q['size']!=p['size']),None)
        if q is None:continue
        budget=max(p['price'],q['price'])
        for r in (p,q):
            f={k:r[k] for k in ('category','colour','brand','size')};f['max_price']=budget
            if len(search.search(filters=f,k=len(rows)+1))!=1:break
        else:
            prefix=f"{p['brand']} {p['colour']} {p['category']} size {p['size']} under {budget}"
            for family,tail in [('for_context','for my friend'),('availability','if you have it'),
                                ('style','nothing too flashy'),('delivery','need it this week'),
                                ('thanks','thank you'),('gift','as a gift')]:
                for correction in (False,True):
                    text=prefix+' '+tail+(f" actually size {q['size']}" if correction else '')
                    target=q['product_id'] if correction else p['product_id']
                    cases.append(dict(id=f'gen-{len(cases)}',text=text,words=text.split(),target=target,
                                      acceptable_ids=[target],expect_abstain=False,
                                      tags=[family,'late_correction' if correction else 'positive_control']))
            # Contradictory requests should not silently pick a size.
            text=prefix+f" size {q['size']} not sure which one"
            cases.append(dict(id=f'gen-{len(cases)}',text=text,words=text.split(),target=None,
                              acceptable_ids=[],expect_abstain=True,tags=['ambiguity']))
            if len(cases)>=1040:break
    return cases

def evaluate_cases(cases):
    a=Agent(Tools());results=[]
    for case in cases:
        a.start(case['id']);commits=[];confidence=[]
        for i,w in enumerate(case['words'],1):
            out=a.observe(w)
            if out.get('commit'):commits.append((i,out['commit']))
            if a.trace[-1].get('stopping',{}).get('eligible'):
                g=a.trace[-1]['stopping'];risk=g.get('risk',{})
                confidence.append({'position':i,'raw':out['confidence'],'proposal':a.proposal,
                                   'cell':risk.get('cell'),'calibrated':risk.get('candidate_confidence'),
                                   'error_upper_95':risk.get('error_upper_95'),'support':risk.get('support_requests')})
        final=a.finish();valid=case.get('acceptable_ids') or ([case['target']] if case.get('target') else [])
        ok=final is None if case.get('expect_abstain') else final in valid
        wrong=sum(pid not in valid for _,pid in commits)
        first=next((i for i,pid in commits if pid in valid),None)
        early=len(case['words'])-first if first and ok and wrong==0 else 0
        results.append(dict(id=case['id'],tags=case['tags'],correct=ok,final=final,
                            wrong_commits=wrong,commits=commits,early_words=early,
                            searches=a.searches,final_reason=getattr(a,'final_reason',''),eligible_prefixes=confidence))
    def agg(rs):
        n=len(rs);return dict(n=n,accuracy=sum(r['correct'] for r in rs)/n,
            wrong_commits=sum(r['wrong_commits'] for r in rs),
            early_words=sum(r['early_words'] for r in rs)/n,
            requests_early=sum(r['early_words']>0 for r in rs),
            searches=sum(r['searches'] for r in rs)/n)
    summary=agg(results);summary['by_tag']={t:agg([r for r in results if t in r['tags']]) for t in sorted({t for r in results for t in r['tags']})}
    return summary,results

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path);ap.add_argument('--out',default='step2_generated');args=ap.parse_args()
    folder=ROOT/'experiments'/'v3';folder.mkdir(parents=True,exist_ok=True)
    if args.data:cases=[json.loads(l) for l in args.data.read_text(encoding='utf8').splitlines() if l.strip()]
    else:
        cases=build();(folder/'stress_development.jsonl').write_text('\n'.join(json.dumps(c) for c in cases)+'\n',encoding='utf8')
    summary,results=evaluate_cases(cases)
    (ROOT/'outputs'/f'{args.out}.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    (ROOT/'outputs'/f'{args.out}_predictions.jsonl').write_text('\n'.join(json.dumps(r) for r in results)+'\n',encoding='utf8')
    print(json.dumps(summary,indent=2))
