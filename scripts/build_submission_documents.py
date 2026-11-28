"""Optional PDF generation. Requires reportlab; core runtime does not."""
import json,html,re
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer
ROOT=Path(__file__).resolve().parents[1];SUB=ROOT/'submission';SUB.mkdir(exist_ok=True)
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleX',fontName='Helvetica-Bold',fontSize=23,leading=27,spaceAfter=16,textColor=colors.HexColor('#102c40')))
styles.add(ParagraphStyle(name='BodyX',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=10,textColor=colors.HexColor('#263f50')))
styles.add(ParagraphStyle(name='SmallX',parent=styles['BodyX'],fontSize=8.6,leading=11.4,spaceAfter=7))
styles.add(ParagraphStyle(name='HeadX',fontName='Helvetica-Bold',fontSize=12,leading=15,spaceBefore=10,spaceAfter=8,textColor=colors.HexColor('#117b70')))
def footer(c,d):
    c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#627989'))
    c.drawString(44,28,'AGENTX / REPRODUCIBLE EXPERIMENTAL EVIDENCE');c.drawRightString(A4[0]-44,28,str(d.page))
def pdf(path,title,blocks):
    doc=SimpleDocTemplate(str(path),pagesize=A4,leftMargin=44,rightMargin=44,topMargin=42,bottomMargin=54,title=title)
    doc.build(blocks,onFirstPage=footer,onLaterPages=footer)
def md_pdf(name,text,compact=False):
    (SUB/(name+'.md')).write_text(text,encoding='utf8');blocks=[]
    for block in text.strip().split('\n\n'):
        line=' '.join(block.splitlines()).replace('`','')
        style='TitleX' if line.startswith('# ') else 'HeadX' if line.startswith('## ') else 'SmallX' if compact else 'BodyX'
        line=re.sub(r'^#{1,2} ','',line)
        blocks.append(Paragraph(html.escape(line),styles[style]))
    pdf(SUB/(name+'.pdf'),name,blocks)
abstract='''# AgentX: Auditable Anticipatory Commerce

AgentX explores how a shopping assistant can prepare a product before a request
ends while avoiding premature displays. It predicts category, colour, size,
brand and price bounds word by word, supports title/model constraints, and keeps
an auditable record of why it commits or waits.

Catalogue-derived vocabularies support English and Hindi-English input,
corrections, exclusions and conservative spelling recovery. Runtime product
retrieval uses the organizer's counted search tool; only fetched rows are
filtered locally. Completion checks all observed constraints and can ask for
clarification instead of selecting an arbitrary product.

An initial closing-frame heuristic earned 0.22 words of average public-dev
earliness with zero wrong commits there. Broader development stress testing
exposed 400 wrong early displays across 1,040 cases. We retain those failures.
The current calibrator uses request-level development observations and rejects
all observed early-release bins at a 1% upper-error limit. The default therefore
earns zero earliness; safe early commitment remains an unresolved objective.

A separate model agent, blind to the implementation, authored open development
cases and two sealed sets. The pre-calibration policy scored 51/60 on sealed A,
with two wrong early displays. The final calibrated version scored 56/60 on
different sealed B, with zero wrong early displays, including 42/46 answerable
requests and 14/14 required abstentions. The parser was not tuned against either
sealed result. These are model-authored tests, not human or organizer hidden data.

On 300 official public-dev requests, the final policy returns 293 correct final
answers, with zero wrong early commits and an evaluator score near 39.06 versus
baseline 20.00. Strict ambiguity abstention trades some final accuracy for
avoiding arbitrary answers. Public dev influenced development.

Inference, tests and evaluation use Python's standard library with no model API
fee or GPU. Ordinary CPU hosting still has a cost. The contribution is the
correction-aware retrieval pipeline, explicit confidence limits and reproducible
evidence, rather than a claim of solved zero-risk anticipation.'''
architecture='''# AgentX - Architecture note

## Data and retrieval

Vocabulary construction reads catalogue attributes and title/model phrases,
then discards product rows. Runtime never reads development requests or target
labels. A counted category prefetch supplies rows for local filtering. Size,
colour, brand and model changes reuse a covering cache; category changes can
use a reserved final query. Default total budget: three calls.

## Prefix interpretation

Normalization covers punctuation, currency, Unicode digits and selected
Devanagari shopping forms. The stateless prefix parser maintains positive and
negative constraints, number phrases, price intersections and correction
supersession. Independent alternatives are retrieved as a union. Explicit model
phrases restrict matching to the appropriate title. Unsupported mandatory
requirements, conflicting readings and multiple exact products can trigger
clarification instead of arbitrary ranking.

## Early-release decision

Eligibility requires enough attributes, one retrieved product, no unresolved
cue or conflicting mention, complete tokens, a settling interval, and a
recognised closing frame. A separate calibrator bins candidate opportunities by
frame, lexical band and prior-correction state. It counts at most one opportunity
per request per bin. Product and request IDs are not prediction features.

Release also requires at least 30 reference requests and a 95% one-sided Wilson
upper error bound at most 0.01. Unknown/thin bins wait. Current fitted bins all
fail this threshold, so the default policy releases only at completion.
Lexical confidence, candidate probability, support and exact reason codes are
separate trace fields. An optional heuristic bypass demonstrates early points
and the resulting delayed-correction failures.

## Completion and validation

finish() rechecks every observed word and returns an ID or abstention reason.
An earlier wrong display remains penalised by the official evaluator even if
the final answer recovers. Source/model hashes were frozen before sealed B.
The linguistic parser hashes are unchanged between independent A and B.

## Evidence and limits

83 regression tests pass. Official public dev: 293/300 final answers, zero wrong
early commits, zero earliness, score about 39.06. Separately authored sealed B:
56/60 responses, with 42/46 answerable and 14/14 abstentions. Author was a model
agent blind to implementation; hidden competition performance is unknown.
Calibration bounds assume representative independent observations, which
correlated synthetic templates cannot establish for unseen traffic.

## Cost and scale

Core runtime uses the standard library, no paid model service or GPU. Prefix
re-parsing and scans over fetched category rows suit this 1,074-product kit.
Larger catalogues require indexed retrieval/count APIs and fresh measurements.'''
md_pdf('ABSTRACT',abstract);md_pdf('ARCHITECTURE',architecture,True)
report='''# Evaluation evidence and limits

## Official public development set

Final calibrated policy: 293/300 final answers, zero wrong early displays, zero
earliness, evaluator score approximately 39.06 versus baseline 20.00. The seven
non-answers count against official accuracy; abstention is not silently counted
as a correct final product. Public dev was used in development.

## Broader and independently authored tests

Generated open development stress: 1,040 requests including 480 late corrections,
480 positive controls and 80 ambiguities. The early heuristic made 400 wrong
displays. The calibrated policy makes none because no risk bin permits release.
An independently authored open 40-case set was used to repair language/model
and ambiguity handling; it is development evidence, not an untouched test.

Sealed A, initial policy: 51/60 responses, 37/46 answerable requests, 14/14
required abstentions, two wrong early displays, zero successful earliness.
Different sealed B, calibrated policy: 56/60 responses, 42/46 answerable, 14/14
required abstentions, zero wrong displays, zero earliness. A/B accuracies are not
a causal before/after comparison. Neither set was used to tune the parser or
fit calibration. The author was a separate model agent, not a human.

## Confidence measurements

Calibration-development validation: 171 candidate observations. Raw lexical
confidence treated as probability had Brier 0.399 and ECE 0.391; the fitted
candidate probabilities had Brier 0.251 and ECE 0.061. Independent B has only
three matched candidate opportunities: calibrated Brier 0.250, ECE 0.500.
This small sample and distribution shift do not establish general calibration.

## Unresolved requirement

The public-dev early heuristic earned positive earliness, but did not withstand
broader delayed-correction testing. The calibrated default waits. There is no
validated policy in this pack that simultaneously demonstrates robust positive
earliness and zero delayed-correction errors across these tests. The identical
prefix/different continuation limitation is documented in CONFIDENCE.md.

## Reproduce and inspect

Run python run_all.py for 83 tests, the freeze audit and official dev evaluation.
Run python scripts/v3_stress.py --data validation/sealed_b.jsonl --out reproduced_b
to replay the now-published independent test. Original one-shot results,
counterexamples, calibration inputs and source/data hashes are included.
Hidden competition performance remains unknown.'''
md_pdf('BENCHMARK_SUMMARY',report)
checklist='''# Submission checklist

## Required folder contents

Upload the abstract (maximum 500 words), three-minute demo video, actual code
repository link and official public-dev outputs into one Google Drive folder.
The architecture note and benchmark evidence support the judging scorecard.
The source ZIP is supplementary and does not replace the repository URL.

## Team fields to complete later

Fill the registered team name, Team ID and team leader in team_details.json.
Repository: https://github.com/shubhamcore/agentx-anticipatory-commerce
The publishing script verifies this URL after push. Supply the final Google
Drive folder URL after uploading and checking evaluator access.

## Final review

Watch the entire demo and understand the current zero-earliness limitation.
The video is a synthesized narration of real traces, not live speech recognition.
Verify that code, reported results and the selected policy agree. Test repository
and Drive access while signed out. Preserve the submission confirmation.

## Submit through the competition portal

Only the registered team leader submits the Drive folder link through the
official Techfest portal. The supplied brief states 30 November 2026, 11:59 PM IST.
Check the portal for updates before submitting. No portal submission has been
performed. Team details were intentionally left blank at the user's request.

## Reproduction

Run python run_all.py. The public repository excludes organizer files; run
scripts/fetch_official_kit.py to retrieve and hash-verify the public starter kit.
The local submission ZIP may include the original kit for the competition's
reproduction convenience. Its ownership remains with the organizer.'''
md_pdf('SUBMISSION_GUIDE',checklist)
(SUB/'SUBMISSION_CHECKLIST.md').write_text(checklist,encoding='utf8')
(SUB/'team_details.json').write_text(json.dumps({'team_name':'','team_id':'','team_leader':'','repository_url':'https://github.com/shubhamcore/agentx-anticipatory-commerce','drive_folder_url':''},indent=2),encoding='utf8')
(SUB/'CODE_REPOSITORY_LINK.txt').write_text('https://github.com/shubhamcore/agentx-anticipatory-commerce\n',encoding='utf8')
print('Prepared PDFs and checklist; abstract words:',len(abstract.split()))
