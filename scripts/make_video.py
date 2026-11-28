"""Optional generated 180-second narrated trace video. Requires Pillow + ffmpeg.

1. Windows: powershell -File scripts/make_narration.ps1
2. python scripts/make_video.py
Narration WAVs can also be supplied as tmp/video/scene_0.wav ... scene_7.wav.
This renders actual recorded engine traces; it is explicitly a generated replay.
"""
import json
import math
from pathlib import Path
import shutil
import subprocess
import textwrap
import wave
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT/'tmp'/'video';TMP.mkdir(parents=True,exist_ok=True)
scenes=json.loads((ROOT/'scripts'/'video_scenes.json').read_text())
traces=json.loads((ROOT/'outputs'/'demo_traces.json').read_text())
ffmpeg=shutil.which('ffmpeg')
if not ffmpeg:raise SystemExit('Install ffmpeg to regenerate video')
W,H,FPS=1280,720,8
fontroot=Path('C:/Windows/Fonts')
def font(size,bold=False):
    for p in [fontroot/('segoeuib.ttf' if bold else 'segoeui.ttf'), Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]:
        if p.exists():return ImageFont.truetype(str(p),size)
    return ImageFont.load_default(size=size)
F={s:font(s) for s in (17,19,22,25,30,38,50,68)}
FB={s:font(s,True) for s in (22,30,38,50,68)}
BG='#08121d';PANEL='#112839';MUTED='#a9bdcc';GREEN='#55e1bd';WHITE='#edf4fa'
def lines(draw,text,xy,width=85,size=22,fill=WHITE,spacing=9):
    x,y=xy
    # Pixel-measured wrapping preserves readability with proportional fonts.
    words=text.split();line=''
    for word in words:
        candidate=(line+' '+word).strip()
        if draw.textlength(candidate,font=F[size])>width and line:
            draw.text((x,y),line,font=F[size],fill=fill);y+=size+spacing;line=word
        else:line=candidate
    if line:draw.text((x,y),line,font=F[size],fill=fill);y+=size+spacing
    return y

audio=[]
for i in range(len(scenes)):
    with wave.open(str(TMP/f'scene_{i}.wav'),'rb') as w:
        params=w.getparams();data=w.readframes(w.getnframes())
        audio.append((params,data))
if any(a[0][:3]!=audio[0][0][:3] for a in audio):raise ValueError('Narration formats differ')
rate=audio[0][0].framerate;framebytes=audio[0][0].nchannels*audio[0][0].sampwidth
lengths=[len(data)/(rate*framebytes) for _,data in audio]
if sum(lengths)>175:raise SystemExit('Narration too long; increase synthesis rate')
slack=180-sum(lengths)
weights=[1,1,2,2,1.5,1,1,1]
durations=[n+slack*w/sum(weights) for n,w in zip(lengths,weights)]
boundaries=[0]
for duration in durations:boundaries.append(boundaries[-1]+duration)
with wave.open(str(TMP/'narration.wav'),'wb') as out:
    out.setparams(audio[0][0])
    for (params,data),duration in zip(audio,durations):
        out.writeframes(data)
        silence=max(0,round(duration*rate)-len(data)//framebytes)
        out.writeframes(b'\x00'*(silence*framebytes))

def render(t):
    scene_index=next((i for i in range(len(scenes)) if t<boundaries[i+1]),len(scenes)-1)
    scene=scenes[scene_index];progress=(t-boundaries[scene_index])/durations[scene_index]
    img=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(img)
    d.text((48,25),'AGENTX  /  ANTICIPATORY COMMERCE',font=F[17],fill=GREEN)
    d.text((1180,25),f'{scene_index+1:02}/08',font=F[17],fill=MUTED)
    d.text((48,67),scene['title'],font=FB[38],fill=WHITE)
    d.rounded_rectangle((46,135,1234,565),radius=18,fill=PANEL)
    kind=scene['kind']
    if kind=='trace':
        demo=traces[scene['trace']];n=len(demo['trace']);position=min(n,max(1,int(progress*(n+3))))
        state=demo['trace'][position-1]
        d.text((72,158),f"{demo.get('source','trace').upper()} / {demo['id']} / {position} OF {n}",font=F[17],fill=GREEN)
        prefix=' '.join(demo['words'][:position]);lines(d,prefix,(72,203),620,size=30)
        risk=state.get('stopping',{}).get('risk',{})
        prob=risk.get('candidate_confidence')
        label=('Shopper authority / no probability claim' if state.get('stopping',{}).get('release_basis')=='explicit_shopper_confirmation' else 'No calibrated candidate estimate') if prob is None else f"P(correct): {prob:.2f} | upper error: {risk.get('error_upper_95',1):.2f}"
        d.text((72,361),label,font=F[19],fill=MUTED)
        reasons=state.get('stopping',{}).get('reason_codes',[])
        lines(d,', '.join(reasons[-2:]),(72,390),610,size=17)
        d.line((725,178,725,535),fill='#345063',width=2)
        y=190
        for k in ['category','colour','size','brand','max_price']:
            d.text((755,y),k.replace('_',' '),font=F[19],fill=MUTED)
            d.text((930,y),str(state['filters'].get(k,'...')),font=F[22],fill=WHITE);y+=44
        early=next((x['commit'] for x in demo['trace'][:position] if x.get('commit')),None)
        commit=early or state.get('proposal')
        d.text((72,440),('PRIOR CONFIRMATION INVALIDATED' if state.get('prior_confirmation_invalidated') else 'SHOPPER-CONFIRMED DISPLAY') if early else 'WAIT / INTERNAL PROPOSAL ONLY',font=F[19],fill=MUTED)
        d.text((72,475),str(commit or 'WAIT'),font=FB[38],fill=GREEN)
        d.text((755,447),f"Counted searches: {state['searches']}",font=F[22],fill=GREEN)
        d.text((755,489),f"Lexical confidence: {state['confidence']:.2f}",font=F[19],fill=MUTED)
        if position==n:d.text((72,532),f"FINAL: {demo['final'] or 'ABSTAIN'}",font=F[19],fill=GREEN)
    elif kind=='results':
        for i,(value,label) in enumerate([('300 / 300','final answers correct'),('0','wrong early displays'),('0','official words early'),('107','regression tests')]):
            x=77+(i%2)*585;y=185+(i//2)*145
            d.text((x,y),value,font=FB[68],fill=GREEN);d.text((x,y+80),label,font=F[25],fill=WHITE)
        d.text((77,511),'Default score: 39.99   |   Baseline: 20.00',font=F[25],fill=WHITE)
    elif kind=='architecture':
        stages=['Word stream','Constraints','Counted search','Rank / revise','Confirm / release']
        for i,label in enumerate(stages):
            x=75+i*232
            d.rounded_rectangle((x,220,x+209,313),radius=13,fill='#1e4258')
            lines(d,label,(x+16,240),180,size=25)
            if i<4:d.text((x+214,246),'>',font=FB[30],fill=GREEN)
        lines(d,'Vocabulary at initialization. Product lookups through counted tools. Every word is observed, including words after an early display.',(85,380),1090,size=30)
    elif kind=='limits':
        d.text((78,175),'4 words early',font=FB[50],fill=GREEN)
        lines(d,'200 synthetic confirmations / unchanged intent / 0 wrong displays',(78,248),1100,size=25)
        d.text((78,319),'200 wrong earlier displays',font=FB[38],fill='#f4bb79')
        lines(d,'200 changes after confirmation. Final answers recover; earlier errors remain.',(78,379),1100,size=25)
        lines(d,'Human-written validation: 0 requests. Local collection form is ready.',(78,467),1100,size=25)
    elif kind=='closing':
        for i,label in enumerate(['107 passing tests','Full benchmark and failure outputs','Private human collection workflow','No model API fees or keys']):
            d.text((90,183+i*78),f'0{i+1}',font=FB[30],fill=GREEN);d.text((165,183+i*78),label,font=F[30],fill=WHITE)
    else:
        d.text((82,182),'Prepare. Check. Explain.',font=FB[68],fill=WHITE)
        d.text((82,270),'Keep the failures visible.',font=FB[68],fill=GREEN)
        lines(d,'A real text-agent trace replay, measured with the unchanged official evaluator. Public development results; hidden performance unknown.',(86,398),1070,size=30)
    sentences=scene['narration'].replace("'", "'").split('. ')
    sentence=sentences[min(len(sentences)-1,int(progress*len(sentences)))]
    lines(d,sentence,(52,594),1175,size=22)
    d.text((52,687),'GENERATED ACTUAL-TRACE REPLAY  |  EXPERIMENTAL EVIDENCE',font=F[17],fill=MUTED)
    d.rounded_rectangle((1060,688,1228,696),radius=4,fill='#294557')
    d.rounded_rectangle((1060,688,1060+int(168*t/180),696),radius=4,fill=GREEN)
    return img

output=ROOT/'submission'/'DEMO_3MIN.mp4'
cmd=[ffmpeg,'-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}',
     '-framerate',str(FPS),'-i','-','-i',str(TMP/'narration.wav'),'-t','180',
     '-c:v','libx264','-preset','fast','-crf','23','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(output)]
process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
try:
    for frame in range(180*FPS):process.stdin.write(render(frame/FPS).tobytes())
finally:process.stdin.close()
if process.wait()!=0:raise SystemExit('ffmpeg failed')
for t in [5,25,60,90,115,140,165,178]:render(t).save(TMP/f'preview_{t}.png')
(ROOT/'outputs'/'video_timing.json').write_text(json.dumps({'duration_seconds':180,'scene_durations':durations,'narration_seconds':lengths,'fps':FPS,'size':[W,H]},indent=2))
print(output)
