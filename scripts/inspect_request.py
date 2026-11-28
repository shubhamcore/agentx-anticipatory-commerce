"""Live word-by-word inference. Request text supplied by the caller only."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'official_kit'))
from submission_agent import Agent
from evaluate import Tools

ap=argparse.ArgumentParser()
ap.add_argument('--text',required=True)
args=ap.parse_args()
tools=Tools();agent=Agent(tools);agent.start('live-request')
print(json.dumps({'event':'POLICY','policy':agent.commit_mode,
                  'calibration_gate_used':agent.commit_mode=='conservative',
                  'heuristic_bypasses_risk_gate':agent.commit_mode=='heuristic'}))
for word in args.text.split():
    agent.observe(word)
    print(json.dumps(agent.trace[-1],ensure_ascii=False))
final=agent.finish()
print(json.dumps({'event':'FULL_REQUEST_CHECK','final':final,'status':agent.final_status,
                  'reason':agent.final_reason,'counted_searches':tools.searches}))
