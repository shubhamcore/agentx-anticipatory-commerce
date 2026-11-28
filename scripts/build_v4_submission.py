"""Optional current submission PDFs from the frozen v4 benchmark (ReportLab)."""
import html,json,re
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph
ROOT=Path(__file__).resolve().parents[1];SUB=ROOT/'submission';SUB.mkdir(exist_ok=True)
s=json.loads((ROOT/'outputs/v4/benchmark.json').read_text());m=s['official']['confirmed'];d=s['diagnostics']
lock=json.loads((ROOT/'experiments/v4/release_freeze.json').read_text());tests=lock['unit_tests_passed']
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TX',fontName='Helvetica-Bold',fontSize=23,leading=28,spaceAfter=16,textColor=colors.HexColor('#102c40')))
styles.add(ParagraphStyle(name='BX',fontName='Helvetica',fontSize=10,leading=14,spaceAfter=10,textColor=colors.HexColor('#263f50')))
styles.add(ParagraphStyle(name='SX',parent=styles['BX'],fontSize=8.7,leading=11.5,spaceAfter=7))
styles.add(ParagraphStyle(name='HX',fontName='Helvetica-Bold',fontSize=12,leading=15,spaceBefore=10,spaceAfter=8,textColor=colors.HexColor('#117b70')))
def footer(c,doc):
    c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#627989'))
    c.drawString(44,28,'AGENTX V4 / EXPLICIT REQUIREMENTS CONFIRMATION');c.drawRightString(A4[0]-44,28,str(doc.page))
def write(name,text,compact=False):
    (SUB/(name+'.md')).write_text(text,encoding='utf8');blocks=[]
    for b in text.strip().split('\n\n'):
        line=' '.join(b.splitlines()).replace('`','')
        style='TX' if line.startswith('# ') else 'HX' if line.startswith('## ') else 'SX' if compact else 'BX'
        blocks.append(Paragraph(html.escape(re.sub(r'^#{1,2} ','',line)),styles[style]))
    SimpleDocTemplate(str(SUB/(name+'.pdf')),pagesize=A4,leftMargin=44,rightMargin=44,topMargin=42,bottomMargin=54,title=name).build(blocks,onFirstPage=footer,onLaterPages=footer)

abstract=f'''# AgentX: Requirement-Confirmed Commerce

AgentX interprets shopping requests as words arrive, prepares matching products
through counted retrieval, and explains when a result can be released. Version
four adds explicit shopper confirmation of the current requirements, with
revision checks that prevent stale confirmations from authorizing a new choice.

The parser supports English and Hindi-English vocabulary, correction
supersession, title/model names, price bounds, exclusions and ambiguity. Ranking
prefers supported synonym readings before an explicitly requested price order.
Genuine unresolved ties still trigger clarification. Generic language fixes
restore all seven previously missed official public-dev answers without adding
request IDs or target product IDs to runtime rules.

On all 300 official public-dev requests, the unchanged evaluator measures 100%
final accuracy, zero wrong early displays and a score of {m['score']:.2f} versus baseline
{s['official']['baseline']['score']:.2f}. Default official earliness remains zero because those requests do not
contain explicit confirmations. This is public development evidence, not an
untouched hidden-test claim.

In a separate 200-request synthetic confirmation protocol, unchanged requirements
produce 100% final accuracy, zero wrong displays and four words of mean
earliness. On the original 1,040-case stress suite without confirmation, the
default makes zero wrong displays, avoiding the earlier heuristic's 400 failures.
When 200 requests change after confirmation, all final answers recover but all
200 earlier displays become wrong. We report this boundary separately: user
confirmation is authorization, not a prediction of an arbitrary future.

The statistical mode retains calibrated risk bounds and currently waits.
Calibration is bound to the runtime fingerprint so parsing or ranking changes
invalidate stale models. A local human-request form, private storage, second-person
label review and author-disjoint test-split instructions are prepared. No
human-written validation requests have yet been collected; earlier model-authored
tests are exposed regression data.

The runtime, {tests} tests and evaluation use Python's standard library without
model API fees, GPU or inference-time network access. Ordinary CPU hosting has
a cost. The system targets the supplied 1,074-product kit; larger stores need
indexed retrieval and fresh evaluation.'''
architecture=f'''# AgentX v4 - Architecture

## Pipeline

Words -> normalized prefix -> correction-aware constraints -> counted retrieval
-> semantic ranking -> current requirement revision -> explicit shopper
confirmation -> early release -> continue reading -> full-request check.

## Interpretation and retrieval

Initialization builds attribute and model vocabularies, then discards product
rows. The runtime never reads development labels. A counted category prefetch
supports local filtering; a changed category can use a reserved completion
query. Full fetched sets prevent top-k truncation from masquerading as uniqueness.
Runtime supports number phrases, selected Hindi/Devanagari forms, bounds,
exclusions, model names, and correction supersession.

## Ranking

A preferred colour reading such as navy in navy blue outranks a cheaper blue
alternative. Generic category families do not manufacture an arbitrary category
preference. Explicit cheapest/highest-price requests can order supported rows.
Product ID stabilizes order only. Genuine top-tier ties require clarification
unless the shopper explicitly permits a choice. Model interpretation is scoped
after category replacements so old category words cannot become new model names.

## Confirmation authority

The default confirmed mode requires enough understood evidence, one supported
candidate, no unresolved cue/conflict, and a confirmation of the current
requirement revision. Negated, quoted, question-form, ambiguous and stale
confirmations are rejected. Apps may call confirm(revision) only after an actual
shopper action; the text-only interface also accepts documented affirmative
confirmation phrases. Confirmation is not a candidate probability claim.

## Continued observation

The agent keeps reading after release. Changed constraints invalidate the
earlier confirmation and completion rechecks all observed words. The official
scorer still penalizes a wrong earlier display. This residual is measured in
the post-confirmation-change diagnostic rather than claimed away.

## Statistical alternative and provenance

The conservative statistical mode requires support >=30 and a 95% one-sided
Wilson upper error bound <=1%; no fitted cell currently passes. Runtime/model
fingerprints prevent stale calibration from authorizing release after code
changes. Human collection is prepared but has zero records. Previous model
sets are exposed regression data, not new human or hidden validation.

## Evidence and scale

{tests} tests pass. Official dev: 300/300 final answers, zero wrong displays,
zero ordinary-request earliness. Explicit synthetic confirmations: four words
early with unchanged intent. A 200-case changed-after-confirmation set exposes
200 wrong earlier displays. The 1,074-row kit uses fetched-category scans;
larger catalogues require indexed search/count APIs and new measurements.'''
evidence=f'''# Complete v4 benchmark

## Official public development set

All 300 requests were rerun with the unchanged official evaluator and baseline.
Confirmed mode: 300/300 final answers, {m['wrong_commits']} wrong early displays,
{m['early_words']:.2f} mean words early, score {m['score']:.4f} versus baseline
{s['official']['baseline']['score']:.2f}, and {m['searches']:.4f} searches/request.
Public dev influenced the repairs; this is not unseen generalization evidence.

## Distinct protocol diagnostics

Original 1,040-case generated stress without confirmation: 100% final responses,
zero wrong early displays and zero earliness. The earlier v3 heuristic's 400 wrong
displays are retained in historical reports.

Explicit confirmation with unchanged requirements: 200/200 final answers,
zero wrong displays and {d['confirmation_respected']['early_words']:.2f} mean words early.
Changed requirements after confirmation: 200/200 final answers, but
{d['post_confirmation_change']['wrong_commits']} wrong earlier displays and zero rewarded earliness.
These synthetic protocols are separate from the official score and must not be
merged into a favourable headline.

## Human and exposed model-authored data

Human-written validation count is zero. The local form, private storage,
authorship declaration, label-review requirements and author-disjoint split
tool are ready. Real people must supply the data. Machine test fixtures are
not counted as human requests.

Earlier model-authored open/A/B sets are exposed regression data. Their current
results remain 40/40, 51/60 and 56/60 respectively. No new untouched human or
organizer hidden evaluation has been run. Historical v3 source/test freezes
remain preserved separately from the v4 release freeze.

## Reproducibility and limits

Run python run_all.py for the kit hash check, {tests} tests, runtime/model audit
and all-request official run. Run python scripts/benchmark_v4.py for policy,
stress and protocol diagnostics. Exact source/model/benchmark hashes are frozen.
Probability calibration is still a limited development estimate; explicit
shopper confirmation is authority to release, not a statistical guarantee.
Ordinary-request early commitment remains unresolved under the strict risk gate.'''
checklist='''# Submission checklist

## Required Google Drive folder

Place the abstract (maximum 500 words), three-minute demo, actual GitHub
repository link and official public-dev outputs together in one folder. Add the
one-page architecture and benchmark report as supporting evidence. A source ZIP
does not replace the repository link.

## Team details deferred

Fill team name, Team ID and registered leader in team_details.json when available.
Repository: https://github.com/shubhamcore/agentx-anticipatory-commerce
The final Google Drive folder URL and access check remain team actions.

## Review the selected policy

The default now requires explicit shopper confirmation for early display.
Ordinary public-dev earliness is zero. The four-word protocol result is synthetic
and conditional on unchanged confirmed requirements. The 200 post-confirmation
wrong displays are reported. Human validation is prepared, not completed.

## Submission action

Only the registered team leader submits the Drive folder link through the
Techfest portal. The supplied brief states 30 November 2026, 11:59 PM IST;
check the portal for changes. No competition-portal submission has been made.
Review the updated video and documents before uploading. Team identities remain
blank by request; no real human test data have been uploaded.'''
write('ABSTRACT',abstract);write('ARCHITECTURE',architecture,True);write('BENCHMARK_SUMMARY',evidence)
write('SUBMISSION_GUIDE',checklist)
(SUB/'SUBMISSION_CHECKLIST.md').write_text(checklist,encoding='utf8')
print('Wrote v4 submission PDFs; abstract words:',len(abstract.split()))
