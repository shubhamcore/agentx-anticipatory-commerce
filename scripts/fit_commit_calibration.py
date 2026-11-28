"""Fit on development only. Independent sealed A/B are explicitly excluded."""
import hashlib,json,os,sys,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'official_kit'))
from submission_agent import Agent
from evaluate import Tools
from agentx.calibration import cell_key,RiskCalibrator,source_fingerprint

def metrics(observations,model):
    pairs=[]
    for row in observations:
        pred=model.predict(row['family'],row['raw'],row['corrected'])['candidate_confidence']
        pairs.append((row['raw'],pred,row['correct']))
    def score(which):
        data=[(r[which],r[2]) for r in pairs if r[which] is not None]
        bins={i:[] for i in range(10)}
        for p,y in data:bins[min(9,int(p*10))].append((p,y))
        ece=sum(len(v)*abs(sum(p for p,y in v)/len(v)-sum(y for p,y in v)/len(v)) for v in bins.values() if v)/max(1,len(data))
        return {'n':len(data),'brier':sum((p-y)**2 for p,y in data)/max(1,len(data)),'ece_10_bins':ece}
    return {'lexical_raw_as_candidate_probability':score(0),'calibrated_candidate_probability':score(1)}

def collect(cases):
    a=Agent(Tools());out=[]
    for c in cases:
        a.start(c['id']);seen=set();valid=c.get('acceptable_ids') or ([c['target']] if c.get('target') else [])
        for w in c['words']:
            a.observe(w);g=a.trace[-1].get('stopping',{})
            if not g.get('eligible'):continue
            corrected=bool(a.parsed.correction_events);key=cell_key(g['family'],g['raw_confidence'],corrected)
            if key in seen:continue
            seen.add(key)
            out.append({'request':c['id'],'family':g['family'],'raw':g['raw_confidence'],
                        'corrected':corrected,'correct':int(a.proposal in valid and not c.get('expect_abstain'))})
    return out

def main():
    os.environ['AGENTX_POLICY']='heuristic'
    paths=[ROOT/'experiments'/'v3'/'stress_development.jsonl',
           ROOT/'validation'/'stress_open.jsonl',ROOT/'official_kit'/'dev.jsonl']
    cases=[];hashes={}
    for path in paths:
        hashes[path.relative_to(ROOT).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
        records=[json.loads(l) for l in path.read_text(encoding='utf8').splitlines() if l.strip()]
        if path.name=='dev.jsonl':
            random.Random(6317).shuffle(records);records=records[:180]
        for r in records:
            r['id']=path.stem+':'+r['id'];cases.append(r)
    train=[];val=[]
    for c in cases:
        (val if int(hashlib.sha256(c['id'].encode()).hexdigest(),16)%5==0 else train).append(c)
    observations=collect(train);counts={}
    for row in observations:
        key=cell_key(row['family'],row['raw'],row['corrected']);cell=counts.setdefault(key,{'n':0,'errors':0})
        cell['n']+=1;cell['errors']+=not row['correct']
    model={'cells':counts,'min_support':30,'max_error_upper':.01,'confidence_bound':'95% one-sided Wilson upper bound on error',
           'runtime_fingerprint':source_fingerprint(ROOT),
           'observation_unit':'first eligible opportunity per request per cell; correlated templates limit inference',
           'development_files_sha256':hashes,'sealed_data_used':False,'train_requests':len(train),'validation_requests':len(val)}
    folder=ROOT/'models';folder.mkdir(exist_ok=True);path=folder/'commit_risk.json'
    path.write_text(json.dumps(model,indent=2),encoding='utf8')
    fitted=RiskCalibrator(path);validation=collect(val)
    report={'train_requests':len(train),'validation_requests':len(val),'train_candidate_observations':len(observations),
            'validation_candidate_observations':len(validation),'metrics':metrics(validation,fitted),
            'allowed_cells':[key for key,c in counts.items() if fitted.predict(*decode(key))['allowed']],
            'note':'Development split for calibration only; parser had seen development sets. Neither independent sealed set used to fit.'}
    report['runtime_fingerprint']=source_fingerprint(ROOT)
    (ROOT/'outputs'/'calibration_report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    (ROOT/'outputs'/'calibration_validation_observations.jsonl').write_text('\n'.join(json.dumps(r) for r in validation)+'\n',encoding='utf8')
    print(json.dumps(report,indent=2))

def decode(key):
    family,band,corrected=key.split('|');return family,1. if band=='exact' else .95,corrected=='corrected'

if __name__=='__main__':main()
