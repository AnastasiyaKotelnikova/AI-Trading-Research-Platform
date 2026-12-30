"""Pure synthetic receipt validation. No native trust or operational authority."""
import hashlib
import json
import re

PROFILE = 'RESTRICTED_LEVEL_1_LOCAL_RECEIPT'
SCHEMA = 'LOCAL_RECEIPT_EVIDENCE_V1'
POLICY_SHA = '55e2b711784576d52cae31a54f55c984c116256e38cc86285b2a7061ca1ae22e'

def fp(record):
    return hashlib.sha256(json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()

def sha(raw):
    if type(raw) is not bytes or not raw:
        raise ValueError('Missing original bytes')
    return hashlib.sha256(raw).hexdigest()

def integer(x):
    if type(x) is not int or not 0 <= x < 2**63:
        raise ValueError('Invalid measurement')
    return x

def review(*, record, expected_receipt, expected_capture, query_bytes, reply_bytes,
           expected_query, expected_reply, clock, expected_clock, fixture_mode=False,
           profile=PROFILE, purpose='PERSONAL_NONCOMMERCIAL'):
    if fixture_mode is not True:
        raise PermissionError('Synthetic fixtures only')
    out = dict(fixture_decision='REJECT', reasons=['INVALID_OR_MISSING_EVIDENCE'],
               actual_assurance_level=None, independent_receipt_time_verified=False,
               actual_clock_verified=False, level_2_qualified=False, native_qualification=False,
               operational_authorization=False, observation_clock_started=False,
               eligible=False, ranking_credit=False, separate_operational_approval_required=True)
    try:
        if profile != PROFILE or purpose != 'PERSONAL_NONCOMMERCIAL':
            raise ValueError('Scope mismatch')
        for anchor in (expected_receipt, expected_capture, expected_query, expected_reply, expected_clock):
            if type(anchor) is not str or not re.fullmatch('[0-9a-f]{64}', anchor):
                raise ValueError('Invalid anchor')
        if sha(query_bytes) != expected_query or sha(reply_bytes) != expected_reply or fp(clock) != expected_clock or fp(record) != expected_receipt:
            raise ValueError('Anchor mismatch')
        links = dict(schema=SCHEMA, profile=PROFILE, policy_sha256=POLICY_SHA,
                     capture_binding_sha256=expected_capture, query_sha256=expected_query,
                     reply_sha256=expected_reply, reply_byte_count=len(reply_bytes),
                     clock_fingerprint=expected_clock, complete=True,
                     uncertainty_method='SYNTHETIC_FIXED_BOUND_V1')
        fields = {'continuity_id','start_utc_ns','end_utc_ns','start_monotonic_ns','end_monotonic_ns','uncertainty_ns','lower_utc_ns','upper_utc_ns'}
        if type(record) is not dict or set(record) != set(links)|fields or any(type(record[k]) is not type(v) or record[k] != v for k,v in links.items()):
            raise ValueError('Invalid record')
        if type(clock) is not dict or set(clock) != {'continuity_id','start_utc_ns','end_utc_ns','start_monotonic_ns','end_monotonic_ns','capture_utc_ns','uncertainty_ns'}:
            raise ValueError('Invalid synthetic clock envelope')
        cid=record['continuity_id']
        if type(cid) is not str or not cid or cid != clock['continuity_id']:
            raise ValueError('Continuity mismatch')
        for k in fields-{'continuity_id'}: integer(record[k])
        for k in set(clock)-{'continuity_id'}: integer(clock[k])
        s,e,m,n,u = (record[k] for k in ('start_utc_ns','end_utc_ns','start_monotonic_ns','end_monotonic_ns','uncertainty_ns'))
        capture=clock['capture_utc_ns']
        if not clock['start_utc_ns'] <= capture <= s <= e <= clock['end_utc_ns'] or not clock['start_monotonic_ns'] <= m <= n <= clock['end_monotonic_ns']:
            raise ValueError('Invalid interval')
        if u != clock['uncertainty_ns'] or record['lower_utc_ns'] != e-u or record['upper_utc_ns'] != e+u:
            raise ValueError('Uncertainty mismatch')
        reasons=[]
        for delta in (abs((e-s)-(n-m)), abs((clock['end_utc_ns']-clock['start_utc_ns'])-(clock['end_monotonic_ns']-clock['start_monotonic_ns'])), abs((s-clock['start_utc_ns'])-(m-clock['start_monotonic_ns'])), abs((e-clock['start_utc_ns'])-(n-clock['start_monotonic_ns']))):
            if delta > 50_000_000: reasons.append('ELAPSED_DIFFERENCE')
        if u > 1_000_000_000: reasons.append('SYNTHETIC_LOCAL_UNCERTAINTY')
        if record['upper_utc_ns']-capture > 120_000_000_000: reasons.append('RECEIPT_DEADLINE')
        out.update(fixture_decision='QUARANTINE' if reasons else 'SYNTHETIC_RECEIPT_CHECKS_PASSED', reasons=sorted(set(reasons)), receipt_fingerprint=expected_receipt, receipt_lower_utc_ns=record['lower_utc_ns'], receipt_upper_utc_ns=record['upper_utc_ns'])
    except (ValueError, KeyError, TypeError, OverflowError, AttributeError):
        pass
    out['report_fingerprint']=fp(out)
    return out
