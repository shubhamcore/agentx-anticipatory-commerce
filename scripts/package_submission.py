"""Build one competition ZIP from tracked source and the verified local kit."""
import argparse,hashlib,json,shutil,subprocess,tempfile,zipfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def digest(data):return hashlib.sha256(data).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--publication',type=Path,required=True,help='JSON returned by the GitHub verification step')
    ap.add_argument('--out',type=Path,default=ROOT/'dist/AgentX_Final_Submission_v4.zip');a=ap.parse_args()
    pub=json.loads(a.publication.read_text(encoding='utf-8-sig'))
    sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    if pub['head']!=sha or pub['private'] or not pub['ci'] or pub['ci'][0]['conclusion']!='success':
        raise SystemExit('Publication must match the public HEAD with passing CI')
    subprocess.run(['git','diff','--exit-code','HEAD'],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,'scripts/audit_protocol.py'],cwd=ROOT,check=True)
    names=subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines()
    with tempfile.TemporaryDirectory(prefix='agentx-package-') as temp:
        dest=Path(temp)/'AgentX';dest.mkdir()
        for name in names:
            target=dest/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,target)
        kit=json.loads((ROOT/'experiments/v4/release_freeze.json').read_text())['official_files']
        for name,expected in kit.items():
            data=(ROOT/'official_kit'/name).read_bytes()
            if digest(data)!=expected:raise SystemExit('Organizer kit hash mismatch: '+name)
            (dest/'official_kit').mkdir(exist_ok=True);(dest/'official_kit'/name).write_bytes(data)
        if (ROOT/'submission/team_details.json').exists():
            shutil.copy2(ROOT/'submission/team_details.json',dest/'submission/team_details.json')
        else:
            (dest/'submission/team_details.json').write_text(json.dumps(dict(team_name='',team_id='',team_leader='',repository_url=pub['url'],drive_folder_url=''),indent=2),encoding='utf8')
        pub.update(google_drive_uploaded=False,competition_portal_submitted=False,team_identity='deferred by user')
        (dest/'PUBLICATION.json').write_text(json.dumps(pub,indent=2),encoding='utf8')
        start='''# Start here - AgentX v4

See PUBLICATION.json for the exact public commit and passing GitHub Actions run.

All seven public-dev final failures are fixed: 300/300, zero wrong displays,
official score 39.9933 versus baseline 20. Ordinary-request default earliness is
still zero. Explicit confirmation earns four words early on 200 synthetic
unchanged-intent cases. On 200 changes after confirmation, all final answers
recover but all 200 earlier displays become wrong. These are separate protocols.
The original 1,040 generated stress cases produce zero wrong displays by default.

Human validation is pending: zero real requests collected. The form, instructions,
private storage, author-disjoint split and one-shot evaluator are included under
human_validation/ and scripts/. Prior model-authored A/B sets are exposed
regression data, not new unseen tests. Read EVALUATION.md and CONFIDENCE.md.

Run python run_all.py for 107 tests, source/data checks and official evaluation.
Run python scripts/benchmark_v4.py for all policy and protocol diagnostics.

Drive_Upload contains the submission-facing abstract, three-minute generated
trace video, actual repository link, official outputs and supporting evidence.
The full source, narration, human collection workflow and reproduction scripts
are elsewhere in this ZIP. The organizer kit is bundled for local competition
reproduction only and remains excluded from the public repository.

Fill submission/team_details.json when team details are available. Review the
video and limitations. Upload Drive_Upload to one accessible Drive folder; the
registered team leader must submit that folder URL through the official portal.
No Drive upload or portal submission has been performed.
'''
        (dest/'START_HERE.md').write_text(start,encoding='utf8')
        drive=dest/'Drive_Upload';drive.mkdir()
        for name,label in [('ABSTRACT.pdf','01_ABSTRACT.pdf'),('DEMO_3MIN.mp4','02_DEMO_3MIN.mp4'),
                           ('CODE_REPOSITORY_LINK.txt','03_CODE_REPOSITORY_LINK.txt'),('ARCHITECTURE.pdf','04_ARCHITECTURE.pdf'),
                           ('BENCHMARK_SUMMARY.pdf','05_BENCHMARK_SUMMARY.pdf')]:shutil.copy2(dest/'submission'/name,drive/label)
        (drive/'06_OFFICIAL_PUBLIC_DEV_OUTPUTS').mkdir()
        for name in ['benchmark.json','official_confirmed.jsonl']:
            shutil.copy2(dest/'outputs/v4'/name,drive/'06_OFFICIAL_PUBLIC_DEV_OUTPUTS'/name)
        (drive/'07_PROTOCOL_EVIDENCE').mkdir()
        for name in ['confirmation_respected_predictions.jsonl','post_confirmation_change_predictions.jsonl','calibration_report.json']:
            shutil.copy2(dest/'outputs/v4'/name,drive/'07_PROTOCOL_EVIDENCE'/name)
        shutil.copy2(dest/'EVALUATION.md',drive/'07_PROTOCOL_EVIDENCE/EVALUATION.md')
        (drive/'00_README.txt').write_text('Official ordinary earliness remains zero. Confirmation gains are conditional; post-confirmation changes still incur wrong earlier displays. Human validation is pending. Team identity and cloud/portal submission are deferred. Read 05_BENCHMARK_SUMMARY.pdf.\n',encoding='utf8')
        manifest={p.relative_to(dest).as_posix():{'bytes':p.stat().st_size,'sha256':digest(p.read_bytes())}
                  for p in sorted(dest.rglob('*')) if p.is_file()}
        (dest/'PACKAGE_MANIFEST.json').write_text(json.dumps({'files':manifest},indent=2),encoding='utf8')
        a.out.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(a.out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for p in sorted(dest.rglob('*')):
                if p.is_file():z.write(p,'AgentX/'+p.relative_to(dest).as_posix())
    with zipfile.ZipFile(a.out) as z:
        if z.testzip() is not None:raise SystemExit('ZIP CRC verification failed')
        for name,record in manifest.items():
            if digest(z.read('AgentX/'+name))!=record['sha256']:raise SystemExit('ZIP hash mismatch: '+name)
    sha256=digest(a.out.read_bytes());a.out.with_suffix('.zip.sha256').write_text(sha256+'  '+a.out.name+'\n',encoding='ascii')
    print(json.dumps({'archive':str(a.out.resolve()),'bytes':a.out.stat().st_size,'sha256':sha256,'verified_files':len(manifest)},indent=2))
if __name__=='__main__':main()
