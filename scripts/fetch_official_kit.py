"""Download the organizer's public kit; verify every expected file by SHA256."""
import hashlib,io,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXPECTED={'catalogue.csv':'59a52102c3e3ae22fb2ee2115451f57d48e384ef60061985f882f2defe159f93',
 'dev.jsonl':'fdccb3bff1d3600ed2dca56bd763f9a4cb61772c1dcd65703db5648bbba4e1ce',
 'evaluate.py':'667e920868619e4bfeec3faa894e8ede5101c1dafed98493e95dbb1ff33144a1',
 'search.py':'9a8ef9bca139a9b8d619ff07ddd08a9f09a0e75c007124f3168698e15e21f0b1',
 'README.md':'cab8c5cd0ee97ce2386c791b03ec5f4777296a2d8bb04a5d335611dcae29a907'}
folder=ROOT/'official_kit';folder.mkdir(exist_ok=True)
if all((folder/n).is_file() and hashlib.sha256((folder/n).read_bytes()).hexdigest()==h for n,h in EXPECTED.items()):
    print('Official kit already verified');raise SystemExit(0)
url='https://drive.google.com/uc?export=download&id=1jEZDOkYD3Am5m1mw7D8bRV-hdRIJuTBy'
with urllib.request.urlopen(url,timeout=45) as response:blob=response.read()
with zipfile.ZipFile(io.BytesIO(blob)) as z:
    for name,digest in EXPECTED.items():
        matches=[n for n in z.namelist() if Path(n).name==name]
        if len(matches)!=1:raise SystemExit('Unexpected official archive layout: '+name)
        data=z.read(matches[0])
        if hashlib.sha256(data).hexdigest()!=digest:raise SystemExit('Official kit changed; review it before updating recorded hashes: '+name)
        (folder/name).write_bytes(data)
print('Downloaded and verified organizer files')
