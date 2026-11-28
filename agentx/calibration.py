"""Request-level empirical commit-risk calibration with fail-closed backoff.

The bound assumes representative independent Bernoulli requests within a bin.
Synthetic templates do not establish those assumptions for hidden traffic.
"""
import json,math,hashlib
from pathlib import Path

def cell_key(family,raw,corrected):
    return family+'|'+('exact' if raw>=.99 else 'inferred')+'|'+('corrected' if corrected else 'plain')

def source_fingerprint(root):
    root=Path(root)
    paths=[root/'submission_agent.py',*sorted((root/'agentx').glob('*.py'))]
    payload='\n'.join(p.relative_to(root).as_posix()+':'+hashlib.sha256(p.read_bytes()).hexdigest() for p in paths)
    return hashlib.sha256(payload.encode()).hexdigest()

def wilson_upper(errors,n,z=1.6448536269514722):
    if n==0:return 1.0
    p=errors/n;z2=z*z
    return min(1.,(p+z2/(2*n)+z*math.sqrt(p*(1-p)/n+z2/(4*n*n)))/(1+z2/n))

class RiskCalibrator:
    def __init__(self,path=None,expected_fingerprint=None):
        self.model=json.loads(Path(path).read_text(encoding='utf8')) if path and Path(path).is_file() else {'cells':{},'min_support':30,'max_error_upper':.01}
        self.ready=bool(self.model['cells'])
        self.compatible=expected_fingerprint is None or self.model.get('runtime_fingerprint')==expected_fingerprint

    def predict(self,family,raw,corrected):
        if not self.compatible:
            return {'cell':cell_key(family,raw,corrected),'support_requests':0,'candidate_confidence':None,
                    'error_upper_95':1.,'supported':False,'allowed':False,'risk_limit':self.model['max_error_upper'],
                    'reason':'calibration_runtime_mismatch'}
        key=cell_key(family,raw,corrected);cell=self.model['cells'].get(key,{'n':0,'errors':0})
        n,e=cell['n'],cell['errors'];supported=n>=self.model['min_support']
        point=(n-e+.5)/(n+1) if n else None
        upper=wilson_upper(e,n)
        return {'cell':key,'support_requests':n,'candidate_confidence':point,
                'error_upper_95':upper,'supported':supported,
                'allowed':supported and upper<=self.model['max_error_upper'],
                'risk_limit':self.model['max_error_upper'],
                'reason':'supported_risk_bound' if supported and upper<=self.model['max_error_upper'] else
                         'insufficient_calibration_support' if not supported else 'empirical_error_bound_too_high'}
