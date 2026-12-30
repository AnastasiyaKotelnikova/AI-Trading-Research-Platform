import unittest
from app import research_local_receipt_v1 as r

class ReceiptTests(unittest.TestCase):
    def fixture(self):
        c=dict(continuity_id='fixture',start_utc_ns=1000000000000,end_utc_ns=1002000000000,start_monotonic_ns=0,end_monotonic_ns=2000000000,capture_utc_ns=1000000000000,uncertainty_ns=1000000)
        q,b=b'query',b'reply'
        x=dict(schema=r.SCHEMA,profile=r.PROFILE,policy_sha256=r.POLICY_SHA,capture_binding_sha256='a'*64,query_sha256=r.sha(q),reply_sha256=r.sha(b),reply_byte_count=len(b),clock_fingerprint=r.fp(c),complete=True,uncertainty_method='SYNTHETIC_FIXED_BOUND_V1',continuity_id='fixture',start_utc_ns=1001000000000,end_utc_ns=1002000000000,start_monotonic_ns=1000000000,end_monotonic_ns=2000000000,uncertainty_ns=1000000,lower_utc_ns=1001999000000,upper_utc_ns=1002001000000)
        return dict(record=x,expected_receipt=r.fp(x),expected_capture='a'*64,query_bytes=q,reply_bytes=b,expected_query=r.sha(q),expected_reply=r.sha(b),clock=c,expected_clock=r.fp(c),fixture_mode=True)
    def test_valid(self):
        a=self.fixture(); out=r.review(**a)
        self.assertEqual(out['fixture_decision'],'SYNTHETIC_RECEIPT_CHECKS_PASSED')
        for k in ('eligible','native_qualification','operational_authorization','independent_receipt_time_verified','level_2_qualified'): self.assertIs(out[k],False)
        self.assertEqual(out,r.review(**a))
    def test_modified_reply(self):
        a=self.fixture(); a['reply_bytes']=b'bad'; self.assertEqual(r.review(**a)['fixture_decision'],'REJECT')
    def test_wrong_profile(self):
        a=self.fixture(); a['profile']='LEVEL_2'; self.assertEqual(r.review(**a)['fixture_decision'],'REJECT')
    def test_native_denied(self):
        a=self.fixture(); a['fixture_mode']=False
        with self.assertRaises(PermissionError): r.review(**a)
    def test_record_mutations(self):
        for k,v in [('complete',False),('reply_byte_count',1),('capture_binding_sha256','b'*64),('query_sha256','b'*64),('clock_fingerprint','b'*64),('policy_sha256','b'*64),('continuity_id','other'),('upper_utc_ns',0),('start_monotonic_ns',3000000000),('uncertainty_method','native')]:
            with self.subTest(k=k):
                a=self.fixture(); a['record'][k]=v; a['expected_receipt']=r.fp(a['record']); self.assertEqual(r.review(**a)['fixture_decision'],'REJECT')
    def test_deadline(self):
        for extra,expected in [(0,'SYNTHETIC_RECEIPT_CHECKS_PASSED'),(1,'QUARANTINE')]:
            a=self.fixture(); x=a['record']; c=a['clock']; end=c['capture_utc_ns']+120000000000-x['uncertainty_ns']+extra
            c['end_utc_ns']=x['end_utc_ns']=end; c['end_monotonic_ns']=x['end_monotonic_ns']=end-c['start_utc_ns']; x['lower_utc_ns']=end-x['uncertainty_ns']; x['upper_utc_ns']=end+x['uncertainty_ns']; a['expected_clock']=x['clock_fingerprint']=r.fp(c); a['expected_receipt']=r.fp(x)
            self.assertEqual(r.review(**a)['fixture_decision'],expected)
