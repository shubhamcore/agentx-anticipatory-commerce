"""Package the committed release source, exact organizer kit and submission folder."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, default=None)
parser.add_argument("--version", choices=["v5", "v6", "v7"], default="v5")
args = parser.parse_args()
version = args.version
if args.out is None:
    args.out = ROOT / "dist" / f"AgentX_Final_Submission_{version}.zip"
commit = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
args.out.parent.mkdir(parents=True,exist_ok=True)
source = subprocess.check_output(["git","archive","--format=zip",commit],cwd=ROOT)
with zipfile.ZipFile(io.BytesIO(source)) as git_zip:
    contents = {name:git_zip.read(name) for name in git_zip.namelist() if not name.endswith("/")}
expected = json.loads(contents["experiments/v4/release_freeze.json"])["official_files"]
for name, digest in expected.items():
    data = (ROOT/"official_kit"/name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit("Organizer kit mismatch: "+name)
    contents["official_kit/"+name] = data
for name in ("ABSTRACT.pdf","ARCHITECTURE.pdf","DEMO_3MIN.mp4","CODE_REPOSITORY_LINK.txt"):
    contents["Drive_Upload/"+name] = contents[f"submission/{version}/"+name]
for name in ("official_cli.jsonl","official_cli.txt","REPORT.md"):
    contents["Drive_Upload/"+name] = contents[f"outputs/{version}/"+name]
contents["START_HERE.md"] = contents[f"submission/{version}/SUBMISSION.md"]
contents["GIT_COMMIT.txt"] = (commit+"\n").encode()
contents["SHA256.json"] = json.dumps({name:hashlib.sha256(data).hexdigest() for name,data in contents.items()},indent=2).encode()
with zipfile.ZipFile(args.out,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
    for name,data in contents.items():
        archive.writestr("AgentX/"+name,data)
with zipfile.ZipFile(args.out) as archive:
    if archive.testzip() is not None:
        raise SystemExit("ZIP CRC error")
    for name,digest in json.loads(archive.read("AgentX/SHA256.json")).items():
        if hashlib.sha256(archive.read("AgentX/"+name)).hexdigest()!=digest:
            raise SystemExit("ZIP manifest mismatch: "+name)
print(args.out.resolve(),len(contents),"files verified",commit)
