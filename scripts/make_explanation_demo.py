"""Generate an offline replay from real calibrated/heuristic traces."""
import json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'official_kit'))
from submission_agent import Agent
from evaluate import Tools
def main():
    text='Strydo green Drift running shoes size 7 under 8000 if you have it actually size 8'
    demos=[]
    for name,policy,request in [('Calibrated wait','conservative',text),('Risky heuristic','heuristic',text),
                                ('Ask for clarification','conservative','I need running shoes size eight')]:
        os.environ['AGENTX_POLICY']=policy;a=Agent(Tools());a.start('demo')
        for word in request.split():a.observe(word)
        final=a.finish()
        demos.append({'label':name,'id':policy,'source':'actual agent trace; demonstration input',
                      'text':request,'words':request.split(),'trace':a.trace,'final':final,
                      'target':None,'correct':True,'searches':a.searches,'final_reason':a.final_reason,
                      'metrics':{'early_words':0,'commits':[]}})
    (ROOT/'outputs/demo_traces.json').write_text(json.dumps(demos,indent=2),encoding='utf8')
    template=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>AgentX decision evidence</title>
<style>*{box-sizing:border-box}body{margin:0;background:#08121d;color:#edf4fa;font:16px/1.6 system-ui}main{max-width:1060px;margin:auto;padding:32px}h1{font-size:38px}button{padding:12px;background:#163d50;color:white;border:1px solid #4a7b8c;border-radius:8px;margin:5px;cursor:pointer}.panel{background:#112839;padding:22px;border-radius:14px;margin:16px 0}#request{font-size:23px;min-height:110px}.future{color:#526979}.seen{color:#60e4bf}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}.label{color:#60e4bf}.note{color:#a8bdca}input{width:55%}@media(max-width:650px){.grid{grid-template-columns:1fr}}</style>
<main><div class="label">AGENTX / MEASURED DECISIONS</div><h1>Why commit? Why wait?</h1><p class="note">Offline replay of actual Python inference. The calibrated default currently earns zero earliness; the heuristic has documented wrong displays.</p><div id="tabs"></div><section class="panel"><div id="request"></div><button id="play">Play</button><input id="seek" type="range" min="0" value="0" aria-label="Words revealed"><span id="position"></span></section><div class="grid"><section class="panel"><h2>Current reading</h2><pre id="filters"></pre><p id="decision" class="label"></p></section><section class="panel"><h2>Risk and exact reasons</h2><pre id="risk"></pre><pre id="reasons"></pre></section></div><section class="panel"><h2>Completion check</h2><p id="final"></p></section><p class="note">Lexical evidence and empirical candidate probability are separate. Training-bin confidence bounds depend on representativeness. No hidden-test or zero-risk early-commit solution is claimed.</p></main>
<script>const demos=__DATA__;let selected=0,pos=0,timer=null;const $=x=>document.getElementById(x);const safe=x=>String(x).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));function stop(){clearInterval(timer);timer=null;$('play').textContent='Play'}function render(){const d=demos[selected],f=pos?d.trace[pos-1]:null;$('seek').max=d.words.length;$('seek').value=pos;$('position').textContent=pos+' / '+d.words.length;$('request').innerHTML=d.words.map((w,i)=>'<span class="'+(i<pos?'seen':'future')+'">'+safe(w)+'</span>').join(' ');$('filters').textContent=JSON.stringify(f?.filters??{},null,2);$('decision').textContent=f?.commit?'COMMIT '+f.commit:'WAIT · internal proposal '+(f?.proposal??'none');$('risk').textContent=JSON.stringify({lexical:f?.confidence??null,...(f?.stopping?.risk??{})},null,2);$('reasons').textContent=(f?.stopping?.reason_codes??[]).join('\n');$('final').textContent=pos===d.words.length?'Final: '+(d.final??'ABSTAIN')+' · '+d.final_reason:'Read the complete request first.';}demos.forEach((d,i)=>{const b=document.createElement('button');b.textContent=d.label;b.onclick=()=>{stop();selected=i;pos=0;render()};$('tabs').appendChild(b)});$('seek').oninput=e=>{stop();pos=Number(e.target.value);render()};$('play').onclick=()=>{if(timer){stop();return}if(pos===demos[selected].words.length)pos=0;$('play').textContent='Pause';timer=setInterval(()=>{pos++;render();if(pos===demos[selected].words.length)stop()},550)};render();</script></html>'''
    (ROOT/'demo.html').write_text(template.replace('__DATA__',json.dumps(demos).replace('<','\\u003c')),encoding='utf8')
    print('Generated actual-trace explanation demo')
if __name__=='__main__':main()
