"""Synthetic transport fixtures only: these are NOT human validation data."""
import http.client,json,sys,tempfile,threading,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from human_collection import validate_record,make_handler
from http.server import ThreadingHTTPServer

def payload():return {'author_id':'participant_1','text':'blue cap under 1000','outcome':'answer',
                      'target_ids':['TEST1'],'tags':['plain'],'human_attestation':True,'consent_publish':False}

class HumanValidationTests(unittest.TestCase):
    def test_missing_authorship_attestation_is_rejected(self):
        p=payload();p['human_attestation']=False
        with self.assertRaises(ValueError):validate_record(p,{'TEST1'})
    def test_ai_assistance_is_not_relabelled_as_human_only(self):
        p=payload();p['ai_assisted']=True
        with self.assertRaises(ValueError):validate_record(p,{'TEST1'})
    def test_unsupported_product_label_is_rejected(self):
        p=payload();p['target_ids']=['MISSING']
        with self.assertRaises(ValueError):validate_record(p,{'TEST1'})
    def test_ambiguous_label_has_no_target(self):
        p=payload();p.update(outcome='abstain',target_ids=[],tags=['ambiguity'])
        r=validate_record(p,{'TEST1'});self.assertTrue(r['expect_abstain']);self.assertIsNone(r['target'])
    def test_records_are_private_and_unreviewed_by_default(self):
        r=validate_record(payload(),{'TEST1'})
        self.assertFalse(r['label_reviewed']);self.assertFalse(r['consent_publish'])
        self.assertEqual(r['words'],['blue','cap','under','1000'])
    def test_author_id_is_not_an_email_address(self):
        p=payload();p['author_id']='name@example.com'
        with self.assertRaises(ValueError):validate_record(p,{'TEST1'})
    def test_local_http_collects_and_exports_without_predictions(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);form=root/'form.html';form.write_text('<h1>Collection</h1>')
            handler=make_handler([{'product_id':'TEST1','title':'Blue Cap'}],root/'records.jsonl',form)
            server=ThreadingHTTPServer(('127.0.0.1',0),handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
                c.request('POST','/api/record',json.dumps(payload()),{'Content-Type':'application/json'})
                r=c.getresponse();self.assertEqual(r.status,201);self.assertTrue(json.loads(r.read())['saved'])
                c.request('GET','/api/export');r=c.getresponse();data=json.loads(r.read().decode().strip())
                self.assertEqual(data['target'],'TEST1');self.assertNotIn('prediction',data)
                c.request('POST','/api/record','[]',{'Content-Type':'application/json'})
                r=c.getresponse();self.assertEqual(r.status,400);r.read()
                c.request('POST','/api/record',json.dumps(payload()),{'Origin':'https://unrelated.example'})
                r=c.getresponse();self.assertEqual(r.status,403);r.read();c.close()
            finally:server.shutdown();server.server_close();thread.join(timeout=3)

if __name__=='__main__':unittest.main()
