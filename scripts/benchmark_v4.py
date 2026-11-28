"""Full official run plus separate confirmation/stress/regression diagnostics."""
import hashlib,json,os,random,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'official_kit'));sys.path.insert(0,str(ROOT/'scripts'))
from submission_agent import Agent
import evaluate as official
import search
from v3_stress import evaluate_cases

def write_rows(path,rows):path.write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n',encoding='utf8')
def confirmation_cases():
    products=search.load_catalogue();random.Random(44119).shuffle(products);positive=[];violations=[]
    for p in products:
        if not p['size']:continue
        other=next((q for q in products if all(q[k]==p[k] for k in ('brand','category','colour')) and q['size']!=p['size']),None)
        if not other:continue
        budget=max(p['price'],other['price'])
        if any(len(search.search(filters={**{k:r[k] for k in ('brand','category','colour','size')},'max_price':budget},k=len(products)+1))!=1 for r in (p,other)):continue
        text=f"{p['brand']} {p['colour']} {p['category']} size {p['size']} under {budget} confirm these requirements thank you very much"
        base={'id':f'confirmation-{len(positive)}','text':text,'words':text.split(),'target':p['product_id'],
              'acceptable_ids':[p['product_id']],'expect_abstain':False,'tags':['confirmation_respected']}
        positive.append(base)
        text+=f" actually size {other['size']}"
        violations.append({**base,'id':f'violation-{len(violations)}','text':text,'words':text.split(),
                           'target':other['product_id'],'acceptable_ids':[other['product_id']],
                           'tags':['post_confirmation_change']})
        if len(positive)==200:break
    return positive,violations

def main():
    out=ROOT/'outputs/v4';out.mkdir(parents=True,exist_ok=True)
    source={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [ROOT/'submission_agent.py',*sorted((ROOT/'agentx').glob('*.py')),*sorted((ROOT/'models').glob('*.json'))]}
    records=[json.loads(l) for l in (ROOT/'official_kit/dev.jsonl').read_text(encoding='utf8').splitlines()]
    baseline,_=official.run(official.BaselineAgent,records)
    summary={'source_sha256':source,'official_evaluator_unchanged':True,
             'official':{'baseline':official.summarise(baseline)},'human_validation':{'status':'pending_human_collection','requests':0},
             'notes':['Public dev and previous model-authored sets are exposed development/regression data.',
                      'Confirmation-mode evidence is conditional on explicit shopper confirmation; it is not ordinary-request earliness.',
                      'Post-confirmation corrections are reported separately and can invalidate an earlier display.']}
    write_rows(out/'official_baseline.jsonl',baseline)
    saved=os.environ.get('AGENTX_POLICY')
    try:
        for mode in ('confirmed','conservative','heuristic'):
            os.environ['AGENTX_POLICY']=mode
            results,lat=official.run(Agent,records);m=official.summarise(results)
            m['latency_mean_ms_word']=1000*statistics.mean(lat)
            m['latency_p95_ms_word']=1000*sorted(lat)[int(.95*(len(lat)-1))]
            m['accuracy_at_least_baseline']=m['accuracy']>=summary['official']['baseline']['accuracy']
            summary['official'][mode]=m
            write_rows(out/f'official_{mode}.jsonl',results)
            print('official',mode,{k:m[k] for k in ('accuracy','wrong_commits','early_words','score')},flush=True)
        os.environ['AGENTX_POLICY']='confirmed'
        suites={'original_delayed_correction_stress':ROOT/'experiments/v3/stress_development.jsonl',
                'model_authored_open_regression':ROOT/'validation/stress_open.jsonl',
                'model_authored_a_exposed_regression':ROOT/'validation/sealed_a.jsonl',
                'model_authored_b_exposed_regression':ROOT/'validation/sealed_b.jsonl'}
        summary['diagnostics']={}
        for name,path in suites.items():
            cases=[json.loads(l) for l in path.read_text(encoding='utf8').splitlines() if l.strip()]
            m,results=evaluate_cases(cases);summary['diagnostics'][name]=m
            write_rows(out/f'{name}.jsonl',results)
            print(name,{k:m[k] for k in ('n','accuracy','wrong_commits','early_words')},flush=True)
        positive,violations=confirmation_cases()
        for name,cases in [('confirmation_respected',positive),('post_confirmation_change',violations)]:
            m,results=evaluate_cases(cases);summary['diagnostics'][name]=m
            write_rows(out/f'{name}_cases.jsonl',cases);write_rows(out/f'{name}_predictions.jsonl',results)
            print(name,{k:m[k] for k in ('n','accuracy','wrong_commits','early_words')},flush=True)
    finally:
        if saved is None:os.environ.pop('AGENTX_POLICY',None)
        else:os.environ['AGENTX_POLICY']=saved
    (out/'benchmark.json').write_text(json.dumps(summary,indent=2),encoding='utf8')

if __name__=='__main__':main()
