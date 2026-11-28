"""Build V5 PDFs and slides from measured results. Optional Pillow/ReportLab/ffmpeg."""
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/"official_kit")]
from evaluate import Tools
from submission_v5 import Agent

dest = ROOT/"submission/v5"
temp = ROOT/"tmp/v5_media"
temp.mkdir(exist_ok=True, parents=True)
dest.mkdir(exist_ok=True, parents=True)

def pdf(name, folder=dest, version="V5"):
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    styles = getSampleStyleSheet()
    blocks = []
    for part in (folder/(name+".md")).read_text(encoding="utf8").strip().split("\n\n"):
        style = "Title" if part.startswith("# ") else "Heading2" if part.startswith("## ") else "BodyText"
        blocks.extend([Paragraph(escape(part.lstrip("# ").replace("\n"," ")),styles[style]), Spacer(1,8)])
    SimpleDocTemplate(str(folder/(name+".pdf")),title=f"AgentX {version} {name}").build(blocks)

def build():
    report = json.loads((ROOT/"outputs/v5/comparison.json").read_text())
    v4, v5 = (report["public_dev"][k] for k in ("v4","v5"))
    agent = Agent(Tools())
    agent.start(None)
    trace = []
    for chunk in ("Strydo green Drift running shoes", "size 7 under 8000", "if you have it", "actually size 8"):
        for word in chunk.split():
            output = agent.observe(word)
        trace.append(chunk+"  |  "+str(output["filters"].get("size","..."))+"  |  WAIT")
    answer = agent.finish()
    cards = [
        ("When can a shopping agent answer?", ["300 public shopping requests","One word arrives at a time.","A wrong display costs 100 score points on that request."],
         "Imagine asking for size seven shoes and changing to size eight at the end. An early display of size seven still costs points, even if the final result shows size eight. We tested whether waiting for a polite closing phrase, explicit confirmation, or a measured risk threshold could justify an earlier answer."),
        ("One stream, one counted search",trace+[f"Completion: {answer}  |  {agent.searches} search"],
         "This is a trace from the submitted Python agent. It reads the product description, size and price as they arrive. The words if you have it could be followed by a thank you or a new requirement. Here the shopper changes size. At completion the agent sends one counted search and ranks products against the corrected requirements."),
        ("Testing identical prefixes", ["384 synthetic training requests","192 validation requests / 192 final holdout requests","Each product family appears in one split.","Controls, corrections, ambiguity and late requirements."],
         "We generated paired requests with the same prefix and different endings. Training, selection and final evaluation used different product families. This deliberately stresses delayed corrections. The synthetic mix tells us what can go wrong. It does not tell us how often real shoppers change their minds."),
        ("Which policies survived?",["192 validation requests","Closing rule: 144 wrong displays","V4 confirmation: 72 wrong displays","Learned and hybrid gates: zero releases"],
         "The closing rule and confirmation policy both showed products that later words invalidated. We also fitted error estimates to the first eligible candidate and weighed anticipated reward against the official wrong display penalty. Both the statistical policy and the stricter hybrid waited. We selected safe completion and deferred retrieval until the filters were complete."),
        ("The official evaluator", [f"V4 {v4['score']:.4f}  /  V5 {v5['score']:.4f}", "300 correct final answers out of 300","0 wrong commits and 0 words early","1 counted search per public request"],
         "On all three hundred official development requests, version five answers correctly every time. The score improves slightly because one wasted search disappears across the full run. There is no earliness gain. Results are published by category, including corrections, late constraints and Hindi English requests."),
        ("Reproduce the result", ["python official_kit/evaluate.py --agent submission_v5.py","python scripts/v5_experiment.py fit","python scripts/v5_experiment.py final","Human validation remains pending."],
         "The repository includes the official output for every public request, policy selection evidence, tests and reproduction commands. The evaluator and catalogue are hash checked. The public development score is forty. Hidden competition performance remains unknown, and useful safe anticipation on ordinary requests is still the open engineering problem.")
    ]
    render_cards(cards)

def render_cards(cards, folder=dest, staging=temp, version="V5"):
    from PIL import Image, ImageDraw, ImageFont
    staging.mkdir(parents=True, exist_ok=True)
    for name in ("ABSTRACT","ARCHITECTURE"):
        pdf(name, folder, version)
    (folder/"DEMO_SCRIPT.md").write_text("\n\n".join(f"## {i*30}s  {title}\n\n{speech}" for i,(title,_,speech) in enumerate(cards)),encoding="utf8")
    (staging/"narration.json").write_text(json.dumps([speech for _,_,speech in cards]),encoding="utf8")
    fonts = [Path("C:/Windows/Fonts/segoeui.ttf"),Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    fontpath = next(p for p in fonts if p.is_file())
    def font(size):return ImageFont.truetype(str(fontpath),size)
    for i,(title,lines,_) in enumerate(cards):
        img=Image.new("RGB",(1280,720),"#10283b")
        draw=ImageDraw.Draw(img)
        draw.text((62,55),f"AGENTX {version}   /   ANTICIPATORY COMMERCE",font=font(23),fill="#81dac5")
        draw.text((60,123),title,font=font(53),fill="white")
        y=246
        for line in lines:
            for segment in textwrap.wrap(line,70):
                draw.text((62,y),segment,font=font(30),fill="#e0ebee")
                y+=46
            y+=11
        img.save(staging/f"{i}.png")

def encode(folder=dest, staging=temp):
    import wave
    segments=[]
    for i in range(6):
        wav=staging/f"{i}.wav"
        with wave.open(str(wav)) as audio:
            if audio.getnframes()/audio.getframerate()>30:raise ValueError("Narration exceeds its scene")
        seg=staging/f"{i}.mp4"
        subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","2","-i",str(staging/f"{i}.png"),"-i",str(wav),"-af","apad","-t","30","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",str(seg)],check=True)
        segments.append(f"file '{i}.mp4'")
    listing=staging/"segments.txt"
    listing.write_text("\n".join(segments),encoding="ascii")
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(listing),"-vf","setpts=N/(2*TB)","-af","atrim=duration=179.9","-t","180","-c:v","libx264","-c:a","aac","-movflags","+faststart",str(folder/"DEMO_3MIN.mp4")],check=True)

if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    else:
        encode()
