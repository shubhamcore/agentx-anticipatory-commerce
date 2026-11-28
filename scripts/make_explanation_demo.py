"""Generate an offline replay from real v4 traces; no simulated decisions."""
import json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'official_kit'))
from submission_agent import Agent
from evaluate import Tools
def main():
    text='Strydo green Drift running shoes size 7 under 8000 confirm these requirements'
    demos=[]
    for name,policy,request in [('Shopper confirms','confirmed',text+' thank you very much'),
                                ('Change after confirmation','confirmed',text+' actually size 8'),
                                ('Ask for clarification','confirmed','I need running shoes size eight'),
                                ('Statistical gate waits','conservative',text+' thank you very much')]:
        os.environ['AGENTX_POLICY']=policy;a=Agent(Tools());a.start('demo')
        for word in request.split():a.observe(word)
        final=a.finish()
        demos.append({'label':name,'id':policy,'source':'actual agent trace; demonstration input',
                      'text':request,'words':request.split(),'trace':a.trace,'final':final,
                      'target':None,'searches':a.searches,'final_reason':a.final_reason,
                      'metrics':{'early_words':0,'commits':[]}})
    (ROOT/'outputs/demo_traces.json').write_text(json.dumps(demos,indent=2),encoding='utf8')
    template=r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>AgentX decision evidence</title>
<style>*{box-sizing:border-box}body{margin:0;background:#08121d;color:#edf4fa;font:16px/1.6 system-ui}main{max-width:1060px;margin:auto;padding:32px}h1{font-size:38px}button{padding:12px;background:#163d50;color:white;border:1px solid #4a7b8c;border-radius:8px;margin:5px;cursor:pointer}.panel{background:#112839;padding:22px;border-radius:14px;margin:16px 0}#request{font-size:23px;min-height:110px}.future{color:#526979}.seen{color:#60e4bf}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}.label{color:#60e4bf}.note{color:#a8bdca}input{width:55%}@media(max-width:650px){.grid{grid-template-columns:1fr}}</style>
<main><div class="label">AGENTX / MEASURED DECISIONS</div><h1>Why commit? Why wait?</h1><p class="note">Offline replay of actual Python inference. The default releases only after explicit shopper confirmation. Changes after confirmation can invalidate earlier displays. Ordinary public-dev earliness remains zero.</p><div id="tabs"></div><section class="panel"><div id="request"></div><button id="play">Play</button><input id="seek" type="range" min="0" value="0" aria-label="Words revealed"><span id="position"></span></section><div class="grid"><section class="panel"><h2>Current reading</h2><pre id="filters"></pre><p id="decision" class="label"></p></section><section class="panel"><h2>Release basis and exact reasons</h2><pre id="risk"></pre><pre id="reasons"></pre></section></div><section class="panel"><h2>Completion check</h2><p id="final"></p></section><p class="note">Shopper confirmation is authority, not a probability guarantee. Statistical calibration is a separate policy. This replay includes a change after confirmation, and human validation remains pending.</p></main>
<script>const demos=__DATA__;let selected=0,pos=0,timer=null;const $=x=>document.getElementById(x);const safe=x=>String(x).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));function stop(){clearInterval(timer);timer=null;$('play').textContent='Play'}function render(){const d=demos[selected],f=pos?d.trace[pos-1]:null;$('seek').max=d.words.length;$('seek').value=pos;$('position').textContent=pos+' / '+d.words.length;$('request').innerHTML=d.words.map((w,i)=>'<span class="'+(i<pos?'seen':'future')+'">'+safe(w)+'</span>').join(' ');$('filters').textContent=JSON.stringify(f?.filters??{},null,2);const early=d.trace.slice(0,pos).find(x=>x.commit)?.commit;$('decision').textContent=f?.prior_confirmation_invalidated?'PRIOR CONFIRMATION INVALIDATED · earlier display '+early:early?'SHOPPER-CONFIRMED DISPLAY '+early:'WAIT · internal proposal '+(f?.proposal??'none');$('risk').textContent=JSON.stringify({lexical:f?.confidence??null,revision:f?.requirement_revision??null,release_basis:f?.stopping?.release_basis??'statistical_gate',probability_claimed:f?.stopping?.risk_probability_claimed??null,...(f?.stopping?.risk??{})},null,2);$('reasons').textContent=(f?.stopping?.reason_codes??[]).join('\n');$('final').textContent=pos===d.words.length?'Final: '+(d.final??'ABSTAIN')+' · '+d.final_reason:'Read the complete request first.';}demos.forEach((d,i)=>{const b=document.createElement('button');b.textContent=d.label;b.onclick=()=>{stop();selected=i;pos=0;render()};$('tabs').appendChild(b)});$('seek').oninput=e=>{stop();pos=Number(e.target.value);render()};$('play').onclick=()=>{if(timer){stop();return}if(pos===demos[selected].words.length)pos=0;$('play').textContent='Pause';timer=setInterval(()=>{pos++;render();if(pos===demos[selected].words.length)stop()},550)};render();</script></html>'''
    (ROOT/'demo.html').write_text(template.replace('__DATA__',json.dumps(demos).replace('<','\\u003c')),encoding='utf8')
    print('Generated actual-trace explanation demo')
if __name__=='__main__':main()
