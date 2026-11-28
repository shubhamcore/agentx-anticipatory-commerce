"""Local human-request collection. No agent, predictions, or AI writing assistance."""
import argparse,csv,json,re,uuid,threading
from datetime import datetime,timezone
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[1]

def validate_record(payload,product_ids):
    if not isinstance(payload,dict):raise ValueError('Expected a JSON object.')
    author=str(payload.get('author_id','')).strip()
    if not re.fullmatch(r'[A-Za-z0-9_-]{2,40}',author):raise ValueError('Use a pseudonymous author ID, 2-40 letters/digits/_/-.')
    text=str(payload.get('text','')).strip()
    if not 4<=len(text)<=8000:raise ValueError('Request must contain 4-8000 characters.')
    if payload.get('human_attestation') is not True:raise ValueError('Human/no-AI authorship attestation is required.')
    if payload.get('ai_assisted') is True:raise ValueError('AI-assisted requests must not be labelled human-only.')
    outcome=payload.get('outcome');ids=payload.get('target_ids',[])
    if not isinstance(ids,list) or any(not isinstance(x,str) or x not in product_ids for x in ids):raise ValueError('Choose existing catalogue product IDs.')
    ids=list(dict.fromkeys(ids))
    if outcome=='answer' and len(ids)!=1:raise ValueError('Select exactly one intended product.')
    if outcome=='choice' and not ids:raise ValueError('Select every acceptable product for an explicit choice.')
    if outcome=='abstain' and ids:raise ValueError('For clarification/unsupported requests, leave products unselected.')
    if outcome not in ('answer','choice','abstain'):raise ValueError('Select an expected outcome.')
    allowed_tags={'plain','late_correction','ambiguity','ranking','code_mixed','confirmed','post_confirmation_change','unsupported'}
    tags=payload.get('tags',[])
    if not isinstance(tags,list) or any(t not in allowed_tags for t in tags):raise ValueError('Invalid scenario tags.')
    return {'id':'human-'+uuid.uuid4().hex,'text':text,'words':text.split(),
            'target':ids[0] if outcome=='answer' else None,'acceptable_ids':ids,
            'expect_abstain':outcome=='abstain','tags':tags,'author_id':author,
            'provenance':'self_reported_human','human_authored':True,'ai_assisted':False,
            'consent_publish':payload.get('consent_publish') is True,'label_reviewed':False,
            'captured_at_utc':datetime.now(timezone.utc).isoformat()}

def make_handler(catalogue,storage,form_path):
    ids={p['product_id'] for p in catalogue}
    write_lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def send(self,status,body,kind='application/json'):
            data=body if isinstance(body,bytes) else json.dumps(body).encode()
            self.send_response(status);self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        def do_GET(self):
            if self.path in ('/','/human-request-form.html'):self.send(200,form_path.read_bytes(),'text/html; charset=utf-8')
            elif self.path=='/api/catalogue':self.send(200,catalogue)
            elif self.path=='/api/export':
                data=storage.read_bytes() if storage.exists() else b''
                self.send(200,data,'application/x-ndjson')
            else:self.send(404,{'error':'Not found'})
        def do_POST(self):
            if self.path!='/api/record':self.send(404,{'error':'Not found'});return
            origin=self.headers.get('Origin')
            if origin:
                parsed=urlparse(origin)
                if parsed.hostname not in ('localhost','127.0.0.1') or parsed.port!=self.server.server_port:
                    self.send(403,{'error':'Local same-origin collection only'});return
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=32768:raise ValueError('Invalid request size')
                payload=json.loads(self.rfile.read(length));record=validate_record(payload,ids)
                storage.parent.mkdir(parents=True,exist_ok=True)
                with write_lock:
                    with storage.open('a',encoding='utf8') as stream:stream.write(json.dumps(record,ensure_ascii=False)+'\n')
                self.send(201,{'saved':True,'id':record['id'],'label_review_required':True})
            except (ValueError,TypeError,KeyError) as error:self.send(400,{'error':str(error)})
    return Handler

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--port',type=int,default=8766)
    ap.add_argument('--output',type=Path,default=ROOT/'human_private/submissions.jsonl');args=ap.parse_args()
    with (ROOT/'official_kit/catalogue.csv').open(encoding='utf8',newline='') as f:catalogue=list(csv.DictReader(f))
    handler=make_handler(catalogue,args.output,ROOT/'human_validation/form.html')
    server=ThreadingHTTPServer(('127.0.0.1',args.port),handler)
    print(f'Human-only collection: http://127.0.0.1:{args.port}/',flush=True)
    print(f'Private local output: {args.output}; no agent predictions are shown.',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=='__main__':main()
