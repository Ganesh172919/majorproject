"""Account-scoped pre-payment review tools, exact invoice arithmetic and case audit.

Operational references are linkage keys, never classifier inputs. No learned
score, fraud finding, payment decision or claimed saving is produced here.
"""
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from statistics import median

from .database import get_connection
from .prevention_schemas import OperationalClaim, ScreenRequest, SaveRequest, ReviewChange, ReviewNote

VERSION = 'prepayment-review-v1'
HISTORY_LIMIT = 1000
TRANSITIONS = {
    'OPEN': {'IN_REVIEW', 'AWAITING_DOCUMENTS', 'ESCALATED'},
    'IN_REVIEW': {'AWAITING_DOCUMENTS', 'ESCALATED', 'RESOLVED'},
    'AWAITING_DOCUMENTS': {'IN_REVIEW', 'ESCALATED', 'RESOLVED'},
    'ESCALATED': {'IN_REVIEW', 'RESOLVED'},
    'RESOLVED': {'IN_REVIEW'},
}
TASKS = {
    'INVOICE_REUSE': 'Compare the original invoice and paid portions against every linked claim; check amendments and split reimbursements.',
    'REPEATED_SERVICE': 'Verify whether these claims describe separate delivered services or a resubmission of the same service.',
    'OVERLAPPING_ADMISSION': 'Obtain admission, discharge and transfer records to explain the overlapping inpatient dates.',
    'LINE_TOTAL_MISMATCH': 'Reconcile quantities, unit prices, discounts and tax against the amount being claimed.',
    'OVER_INVOICE': 'Reconcile the claimed amount with the supplied invoice total and any separate supporting invoices.',
    'OUTSIDE_COVERAGE_DATES': 'Check the actual policy schedule, continuity and endorsements before deciding coverage.',
    'PEER_AMOUNT_OUTLIER': 'Compare case complexity, service scope and negotiated tariffs before interpreting the price difference.',
}


class PreventionError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def money(value):
    return format(Decimal(value).quantize(Decimal('.01')), '.2f')


def now():
    return datetime.now(timezone.utc).isoformat()


def _active(records):
    by_ref = {r.claim_ref: r for r in records}
    replaced = set()
    successor = {}
    for row in records:
        target = row.replaces_claim_ref
        if not target:
            continue
        if target not in by_ref:
            raise PreventionError('An amendment must reference a claim in this upload or the selected saved history')
        prior = by_ref[target]
        if (prior.member_ref, prior.provider_ref) != (row.member_ref, row.provider_ref):
            raise PreventionError('An amendment must preserve its member and provider references')
        if target in successor:
            raise PreventionError('A claim already has a replacement; amend the latest version instead', 409)
        successor[target] = row.claim_ref
        replaced.add(target)
    for ref in by_ref:
        seen = set()
        cursor = ref
        while cursor in successor:
            if cursor in seen:
                raise PreventionError('Claim amendments contain a cycle')
            seen.add(cursor)
            cursor = successor[cursor]
    return [r for r in records if r.claim_ref not in replaced], replaced


def analyze(records, history=()):
    """No model calls and no outcome labels; comparisons use this owner's evidence."""
    combined = {r.claim_ref: r for r in history}
    for row in records:
        if row.claim_ref in combined and combined[row.claim_ref].model_dump(mode='json') != row.model_dump(mode='json'):
            raise PreventionError('A saved claim reference has different evidence; submit a new reference with replaces_claim_ref', 409)
        combined[row.claim_ref] = row
    active, replaced = _active(list(combined.values()))
    invoices, services, members, peers = (defaultdict(list) for _ in range(4))
    for row in active:
        if row.invoice_ref:
            invoices[(row.provider_ref, row.invoice_ref)].append(row)
        if row.service_code:
            services[(row.member_ref, row.provider_ref, row.service_code, row.service_start, row.service_end)].append(row)
            peers[(row.service_code, row.claim_type)].append(row)
        if row.claim_type == 'Inpatient':
            members[row.member_ref].append(row)
    reports = []
    for row in records:
        findings = []
        checks = {}
        def add(code, severity, observation, evidence, alternatives):
            findings.append({'id': digest([row.claim_ref, code])[:16], 'code': code, 'severity': severity,
                             'observation': observation, 'evidence': evidence,
                             'alternative_explanations': alternatives, 'verification_step': TASKS[code]})
        if row.claim_ref not in replaced:
            linked = [r for r in invoices.get((row.provider_ref, row.invoice_ref), []) if r.claim_ref != row.claim_ref] if row.invoice_ref else []
            checks['invoice_reuse'] = 'COMPLETED' if row.invoice_ref else 'NOT_ASSESSED'
            if linked:
                add('INVOICE_REUSE', 'HIGH', 'The same provider invoice reference appears on another active claim.',
                    {'invoice_ref': row.invoice_ref, 'related_claim_refs': [r.claim_ref for r in linked[:12]], 'related_count': len(linked)},
                    ['Split reimbursements or different covered invoice portions', 'Invoice numbering error'])
            linked = [r for r in services.get((row.member_ref, row.provider_ref, row.service_code, row.service_start, row.service_end), [])
                      if r.claim_ref != row.claim_ref and abs(r.amount_inr-row.amount_inr) <= max(Decimal('1'), row.amount_inr*Decimal('.02'))] if row.service_code else []
            checks['repeated_service'] = 'COMPLETED' if row.service_code else 'NOT_ASSESSED'
            if linked:
                add('REPEATED_SERVICE', 'MEDIUM', 'Member, provider, service code and service dates repeat with an amount within 2% (minimum INR 1).',
                    {'related_claim_refs': [r.claim_ref for r in linked[:12]], 'related_count': len(linked), 'amount_inr': money(row.amount_inr)},
                    ['Separate legitimate services with the same code', 'A correction not linked as an amendment'])
            overlaps = [r for r in members.get(row.member_ref, []) if r.claim_ref != row.claim_ref and r.provider_ref != row.provider_ref
                        and max(r.service_start, row.service_start) <= min(r.service_end, row.service_end)] if row.claim_type == 'Inpatient' else []
            checks['overlapping_admission'] = 'COMPLETED' if row.claim_type == 'Inpatient' else 'NOT_APPLICABLE'
            if overlaps:
                add('OVERLAPPING_ADMISSION', 'MEDIUM', 'Inpatient service dates overlap at different providers for the same member.',
                    {'related_count': len(overlaps), 'related_claim_refs': [r.claim_ref for r in overlaps[:12]],
                     'overlaps': [{'claim_ref': r.claim_ref, 'overlap_start': max(row.service_start,r.service_start).isoformat(),
                                   'overlap_end': min(row.service_end,r.service_end).isoformat()} for r in overlaps[:12]]},
                    ['Same-day hospital transfer', 'Incorrect discharge or admission date'])
            checks['line_arithmetic'] = 'COMPLETED' if row.claimed_items else 'NOT_ASSESSED'
            if row.claimed_items:
                calculated = sum((item.quantity*item.unit_price_inr-item.discount_inr+item.tax_inr for item in row.claimed_items), Decimal('0'))
                if calculated != row.amount_inr:
                    add('LINE_TOTAL_MISMATCH', 'HIGH', 'Claimed line items do not add up to the claimed amount in exact paise.',
                        {'calculated_inr': money(calculated), 'claimed_inr': money(row.amount_inr), 'difference_inr': money(row.amount_inr-calculated),
                         'formula': 'sum(quantity * unit_price - line_discount + line_tax)'}, ['Missing line or transcription error'])
            checks['invoice_ceiling'] = 'COMPLETED' if row.invoice_total_inr is not None else 'NOT_ASSESSED'
            if row.invoice_total_inr is not None and row.amount_inr > row.invoice_total_inr:
                add('OVER_INVOICE', 'HIGH', 'The amount claimed exceeds the supplied invoice total.',
                    {'claimed_inr': money(row.amount_inr), 'invoice_total_inr': money(row.invoice_total_inr),
                     'difference_inr': money(row.amount_inr-row.invoice_total_inr)}, ['Another supporting invoice was omitted'])
            checks['coverage_dates'] = 'COMPLETED' if row.coverage_start else 'NOT_ASSESSED'
            if row.coverage_start and (row.service_start < row.coverage_start or row.service_end > row.coverage_end):
                add('OUTSIDE_COVERAGE_DATES', 'MEDIUM', 'Service dates extend beyond the supplied policy coverage dates.',
                    {'service_start': row.service_start.isoformat(), 'service_end': row.service_end.isoformat(),
                     'coverage_start': row.coverage_start.isoformat(), 'coverage_end': row.coverage_end.isoformat()},
                    ['Policy renewal, continuity or an endorsement', 'An incorrectly entered policy period'])
            reference = [r for r in peers.get((row.service_code,row.claim_type), []) if r.provider_ref != row.provider_ref
                         and r.member_ref != row.member_ref and r.service_start <= row.service_start]
            enough = len(reference) >= 5 and len({r.member_ref for r in reference}) >= 5 and len({r.provider_ref for r in reference}) >= 2
            checks['peer_amount'] = 'COMPLETED' if enough else 'INSUFFICIENT_PEERS'
            if enough:
                center = median([r.amount_inr for r in reference]);mad = median([abs(r.amount_inr-center) for r in reference])
                # Fixed exploratory threshold, not a medical fee schedule or trained probability.
                threshold = max(center*2, center+Decimal('5.1891')*mad)
                if center > 0 and row.amount_inr > threshold:
                    add('PEER_AMOUNT_OUTLIER', 'MEDIUM', 'The amount exceeds both twice the peer median and the fixed robust amount threshold.',
                        {'peer_count': len(reference), 'distinct_members': len({r.member_ref for r in reference}),
                         'distinct_providers': len({r.provider_ref for r in reference}), 'median_inr': money(center),
                         'mad_inr': money(mad), 'threshold_inr': money(threshold), 'claimed_inr': money(row.amount_inr),
                         'baseline': 'Same service code/type, other providers/members, no later service starts'},
                        ['Different clinical complexity or service scope', 'Different negotiated tariffs; no case-mix adjustment'])
        reports.append({'claim_ref': row.claim_ref, 'amount_inr': money(row.amount_inr), 'superseded': row.claim_ref in replaced,
                        'priority': 'P2' if any(f['severity']=='HIGH' for f in findings) else 'P3' if findings else 'P4',
                        'findings': findings, 'checks': checks,
                        'next_steps': [f['verification_step'] for f in findings], 'requires_human_review': True})
    flagged = [r for r in reports if r['findings']]
    return {'method_version': VERSION, 'amount_currency': 'INR', 'records': reports,
            'summary': {'claims': len(records), 'claims_with_alerts': len(flagged), 'findings': sum(len(r['findings']) for r in reports),
                        'submitted_amount_inr': money(sum((r.amount_inr for r in records), Decimal('0'))),
                        'review_amount_inr': money(sum((Decimal(r['amount_inr']) for r in flagged), Decimal('0')))},
            'history': {'records_considered': len(history), 'active_records': len(active), 'excluded_amendments': len(replaced)},
            'limitations': ['Alerts identify evidence to verify, not proven fraud, payment eligibility or prevented loss.',
                           'Account-scoped supplied evidence only; references do not prove real-world identity or document authenticity.',
                           'Peer amount checks use a fixed heuristic without clinical case-mix adjustment or external validation.',
                           'Missing optional evidence is reported as not assessed; absence of alerts never means a claim is approved.']}


def ensure_tables(conn):
    for sql in (
        '''CREATE TABLE IF NOT EXISTS prevention_claims (user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
           claim_ref TEXT NOT NULL, payload_json TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(user_id,claim_ref))''',
        '''CREATE TABLE IF NOT EXISTS prevention_runs (id INTEGER PRIMARY KEY AUTOINCREMENT,
           user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, request_key TEXT NOT NULL, request_sha256 TEXT NOT NULL,
           records_json TEXT NOT NULL, report_json TEXT NOT NULL, history_sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
           UNIQUE(user_id,request_key))''',
        '''CREATE TABLE IF NOT EXISTS prevention_reviews (id INTEGER PRIMARY KEY AUTOINCREMENT,
           user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, run_id INTEGER NOT NULL REFERENCES prevention_runs(id) ON DELETE CASCADE,
           claim_ref TEXT NOT NULL, status TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, resolution TEXT,
           created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE(run_id,claim_ref))''',
        '''CREATE TABLE IF NOT EXISTS prevention_events (id INTEGER PRIMARY KEY AUTOINCREMENT,
           user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, review_id INTEGER NOT NULL REFERENCES prevention_reviews(id) ON DELETE CASCADE,
           from_status TEXT, to_status TEXT NOT NULL, resolution TEXT, note TEXT NOT NULL, created_at TEXT NOT NULL)''',
        'CREATE INDEX IF NOT EXISTS prevention_owner_runs ON prevention_runs(user_id,id)',
        'CREATE INDEX IF NOT EXISTS prevention_latest_review ON prevention_reviews(user_id,claim_ref,id)',
    ):
        conn.execute(sql)


def _history(conn, user_id):
    rows = conn.execute('SELECT payload_json FROM prevention_claims WHERE user_id=? ORDER BY claim_ref LIMIT ?', (user_id,HISTORY_LIMIT+1)).fetchall()
    if len(rows) > HISTORY_LIMIT:
        raise PreventionError('Saved history exceeds the bounded review limit; reconcile the ledger before further screening', 409)
    return [OperationalClaim.model_validate_json(r['payload_json']) for r in rows]


def screen(user_id, request: ScreenRequest):
    with closing(get_connection()) as conn, conn:
        ensure_tables(conn)
        history = _history(conn,user_id) if request.include_history else []
    result = analyze(request.records,history)
    result['history']['included'] = request.include_history
    return result


def save_run(user_id, request: SaveRequest):
    values = request.model_dump(mode='json',exclude={'request_key'});request_hash = digest(values)
    with closing(get_connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE');ensure_tables(conn)
        existing = conn.execute('SELECT id,request_sha256 FROM prevention_runs WHERE user_id=? AND request_key=?', (user_id,request.request_key)).fetchone()
        if existing:
            if existing['request_sha256'] != request_hash:
                raise PreventionError('This request key already identifies different evidence',409)
            run_id = existing['id']
        else:
            saved = _history(conn,user_id)
            # Check conflicts against the entire saved ledger even when history screening is off.
            by_ref = {r.claim_ref:r for r in saved}
            for row in request.records:
                if row.claim_ref in by_ref and row.model_dump(mode='json') != by_ref[row.claim_ref].model_dump(mode='json'):
                    raise PreventionError('A saved claim reference has different evidence; submit an explicit amendment',409)
            if len(set(by_ref)|{r.claim_ref for r in request.records}) > HISTORY_LIMIT:
                raise PreventionError('This upload would exceed the 1,000-record account history limit',409)
            # Turning off history comparison must never turn off ledger integrity.
            # Validate the complete amendment graph while the write lock is held.
            _active(list({**by_ref,**{row.claim_ref:row for row in request.records}}.values()))
            history = saved if request.include_history else []
            result = analyze(request.records,history);result['history']['included'] = request.include_history
            stamp = now();records = [r.model_dump(mode='json') for r in request.records]
            cursor = conn.execute('INSERT INTO prevention_runs (user_id,request_key,request_sha256,records_json,report_json,history_sha256,created_at) VALUES (?,?,?,?,?,?,?)',
                                  (user_id,request.request_key,request_hash,canonical(records),canonical(result),digest([r.model_dump(mode='json') for r in history]),stamp))
            run_id = cursor.lastrowid
            for row in request.records:
                conn.execute('INSERT OR IGNORE INTO prevention_claims VALUES (?,?,?,?)', (user_id,row.claim_ref,canonical(row.model_dump(mode='json')),stamp))
                cursor = conn.execute('INSERT INTO prevention_reviews (user_id,run_id,claim_ref,status,created_at,updated_at) VALUES (?,?,?,?,?,?)', (user_id,run_id,row.claim_ref,'OPEN',stamp,stamp))
                conn.execute('INSERT INTO prevention_events (user_id,review_id,to_status,note,created_at) VALUES (?,?,?,?,?)', (user_id,cursor.lastrowid,'OPEN','Screening saved; human verification remains required.',stamp))
    return get_run(user_id,run_id)


def get_run(user_id,run_id):
    with closing(get_connection()) as conn, conn:
        ensure_tables(conn);conn.execute('BEGIN')
        row = conn.execute('SELECT * FROM prevention_runs WHERE id=? AND user_id=?',(run_id,user_id)).fetchone()
        if row is None:raise PreventionError('Review run not found',404)
        reviews = [dict(r) for r in conn.execute('SELECT id,claim_ref,status,version,resolution,updated_at FROM prevention_reviews WHERE run_id=? AND user_id=? ORDER BY id',(run_id,user_id))]
        try:
            replacements=_amendments(_history(conn,user_id));amendment_state='VERIFIED'
        except PreventionError:
            # Preserve historical evidence even if current ledger integrity needs
            # reconciliation. New investigations must abstain in this state.
            replacements=None;amendment_state='UNAVAILABLE'
    return {'id':row['id'],'created_at':row['created_at'],'records':json.loads(row['records_json']), 'report':json.loads(row['report_json']),
            'history_sha256':row['history_sha256'],'reviews':reviews,'current_replacements':replacements,'amendment_state':amendment_state}


def _amendments(records):
    _active(records)  # Reject missing parents, forks, identity changes and cycles.
    return {row.replaces_claim_ref:row.claim_ref for row in records if row.replaces_claim_ref}


def claim_lineage(user_id,claim_ref):
    """Minimal owner-scoped amendment history, never demographic/model inputs."""
    with closing(get_connection()) as conn,conn:
        ensure_tables(conn);conn.execute('BEGIN')
        records=_history(conn,user_id);by_ref={row.claim_ref:row for row in records}
        if claim_ref not in by_ref:raise PreventionError('Claim lineage not found',404)
        successors=_amendments(records)
        cursor=claim_ref
        while by_ref[cursor].replaces_claim_ref:cursor=by_ref[cursor].replaces_claim_ref
        root=cursor;chain=[]
        while True:
            chain.append(by_ref[cursor])
            if cursor not in successors:break
            cursor=successors[cursor]
        cases={row['claim_ref']:dict(row) for row in conn.execute('''
            SELECT r.id,r.run_id,r.claim_ref,r.status,r.version,r.resolution
            FROM prevention_reviews r JOIN
              (SELECT max(id) AS id FROM prevention_reviews WHERE user_id=? GROUP BY claim_ref) latest
              ON latest.id=r.id WHERE r.user_id=?''',(user_id,user_id))}
        nodes=[]
        for index,row in enumerate(chain):
            prior=chain[index-1] if index else None
            serialized=row.model_dump(mode='json')
            prior_values=prior.model_dump(mode='json') if prior else {}
            nodes.append({'claim_ref':row.claim_ref,'replaces_claim_ref':row.replaces_claim_ref,
                'current':row.claim_ref==cursor,'amount_inr':money(row.amount_inr),
                'amount_change_inr':money(row.amount_inr-prior.amount_inr) if prior else None,
                'changed_fields':[key for key in sorted(serialized) if key not in ('claim_ref','replaces_claim_ref') and serialized[key]!=prior_values[key]] if prior else [],
                'service_start':row.service_start.isoformat(),'service_end':row.service_end.isoformat(),
                'latest_case':cases.get(row.claim_ref)})
        snapshot=now()
    result={'schema_version':'claim-lineage-v1','requested_claim_ref':claim_ref,'root_claim_ref':root,
        'current_claim_ref':cursor,'requested_is_current':claim_ref==cursor,'nodes':nodes,
        'snapshot_utc':snapshot,'model_calls':0,'requires_human_review':True,
        'scope':'Account-supplied amendment linkage, not verified identity, invoice authenticity, fraud or an insurance decision.'}
    return {**result,'content_sha256':digest(result)}


def list_runs(user_id):
    with closing(get_connection()) as conn, conn:
        ensure_tables(conn)
        rows = conn.execute('SELECT id,created_at,report_json FROM prevention_runs WHERE user_id=? ORDER BY id DESC LIMIT 50',(user_id,)).fetchall()
    return {'runs':[{'id':r['id'],'created_at':r['created_at'],'summary':json.loads(r['report_json'])['summary']} for r in rows]}


def review_queue(user_id, status='ACTIVE', priority='ALL', query='', page=1, limit=25):
    """Latest case per claim, with current amendment exclusions and one read snapshot.

    JSON projections keep large related-claim evidence out of the queue result.
    Full immutable evidence remains available through the original saved run.
    """
    if status not in {'ACTIVE','ALL',*TRANSITIONS} or priority not in {'ALL','P2','P3','P4'}:
        raise PreventionError('Invalid queue filter')
    if not 1 <= page <= 1000 or not 1 <= limit <= 50 or len(query)>64:
        raise PreventionError('Invalid queue page or search length')
    with closing(get_connection()) as conn,conn:
        ensure_tables(conn);conn.execute('BEGIN')
        replaced={r[0] for r in conn.execute("SELECT json_extract(payload_json,'$.replaces_claim_ref') FROM prevention_claims WHERE user_id=?",(user_id,)) if r[0]}
        sql='''WITH latest AS (SELECT MAX(id) AS id FROM prevention_reviews WHERE user_id=? GROUP BY claim_ref)
        SELECT r.id,r.run_id,r.claim_ref,r.status,r.version,r.resolution,r.created_at,r.updated_at,
          json_extract(s.value,'$.priority') AS priority,json_extract(s.value,'$.amount_inr') AS amount_inr,
          json_extract(c.value,'$.member_ref') AS member_ref,json_extract(c.value,'$.provider_ref') AS provider_ref,
          (SELECT json_group_array(json_extract(f.value,'$.code')) FROM json_each(s.value,'$.findings') AS f) AS finding_codes
        FROM latest JOIN prevention_reviews AS r ON r.id=latest.id
          JOIN prevention_runs AS u ON u.id=r.run_id AND u.user_id=r.user_id
          JOIN json_each(u.report_json,'$.records') AS s ON json_extract(s.value,'$.claim_ref')=r.claim_ref
          JOIN json_each(u.records_json) AS c ON json_extract(c.value,'$.claim_ref')=r.claim_ref
        WHERE r.user_id=? ORDER BY r.id'''
        items=[]
        for raw in conn.execute(sql,(user_id,user_id)):
            if raw['claim_ref'] in replaced:continue
            if len(items)>=HISTORY_LIMIT:raise PreventionError('The queue exceeds 1,000 latest cases; reconcile retained review history before loading it',409)
            item=dict(raw);item['finding_codes']=json.loads(item['finding_codes'])
            if item['priority'] not in {'P2','P3','P4'} or item['amount_inr'] is None:
                raise PreventionError('Saved screening metadata is unavailable; no queue totals produced',503)
            items.append(item)
    active=[item for item in items if item['status']!='RESOLVED']
    summary={'latest_cases':len(items),'unresolved':len(active),'resolved':len(items)-len(active),
             'priority_counts':{p:sum(row['priority']==p for row in active) for p in ('P2','P3','P4')},
             'review_amount_inr':money(sum((Decimal(row['amount_inr']) for row in active),Decimal('0')))}
    search=query.strip().upper()
    filtered=[row for row in items if (status=='ALL' or (row['status']!='RESOLVED' if status=='ACTIVE' else row['status']==status))
              and (priority=='ALL' or row['priority']==priority)
              and (not search or any(search in row[field].upper() for field in ('claim_ref','member_ref','provider_ref')))]
    filtered.sort(key=lambda row:({'P2':0,'P3':1,'P4':2}[row['priority']],row['created_at'],row['id']))
    offset=(page-1)*limit
    return {'items':filtered[offset:offset+limit],'summary':summary,'total_filtered':len(filtered),
            'page':page,'limit':limit,'page_count':max(1,(len(filtered)+limit-1)//limit),
            'snapshot_utc':now(),'scope':'Latest account case per claim; currently superseded claim versions excluded. Amounts are review workload, not proven fraud or prevented loss.'}


def review_detail(user_id,review_id):
    with closing(get_connection()) as conn, conn:
        ensure_tables(conn)
        row = conn.execute('SELECT * FROM prevention_reviews WHERE id=? AND user_id=?',(review_id,user_id)).fetchone()
        if row is None:raise PreventionError('Review case not found',404)
        events = [dict(r) for r in conn.execute('SELECT from_status,to_status,resolution,note,created_at FROM prevention_events WHERE review_id=? ORDER BY id',(review_id,))]
    for event in events:event['type']='CREATED' if event['from_status'] is None else 'NOTE' if event['from_status']==event['to_status'] else 'TRANSITION'
    return {**dict(row),'events':events,'allowed_transitions':sorted(TRANSITIONS[row['status']])}


def change_review(user_id,review_id,change:ReviewChange):
    with closing(get_connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE');ensure_tables(conn)
        row = conn.execute('SELECT * FROM prevention_reviews WHERE id=? AND user_id=?',(review_id,user_id)).fetchone()
        if row is None:raise PreventionError('Review case not found',404)
        if row['version'] != change.expected_version:raise PreventionError('Another action updated this case; reload before editing',409)
        if change.status not in TRANSITIONS[row['status']]:raise PreventionError('This review transition is not allowed',409)
        stamp = now()
        conn.execute('UPDATE prevention_reviews SET status=?,version=version+1,resolution=?,updated_at=? WHERE id=?', (change.status,change.resolution,stamp,review_id))
        conn.execute('INSERT INTO prevention_events (user_id,review_id,from_status,to_status,resolution,note,created_at) VALUES (?,?,?,?,?,?,?)', (user_id,review_id,row['status'],change.status,change.resolution,change.note.strip(),stamp))
    return review_detail(user_id,review_id)


def add_review_note(user_id,review_id,change:ReviewNote):
    with closing(get_connection()) as conn,conn:
        conn.execute('BEGIN IMMEDIATE');ensure_tables(conn)
        row=conn.execute('SELECT * FROM prevention_reviews WHERE id=? AND user_id=?',(review_id,user_id)).fetchone()
        if row is None:raise PreventionError('Review case not found',404)
        if row['version']!=change.expected_version:raise PreventionError('Another action updated this case; reload before editing',409)
        stamp=now();conn.execute('UPDATE prevention_reviews SET version=version+1,updated_at=? WHERE id=?',(stamp,review_id))
        conn.execute('INSERT INTO prevention_events (user_id,review_id,from_status,to_status,resolution,note,created_at) VALUES (?,?,?,?,?,?,?)',
                     (user_id,review_id,row['status'],row['status'],row['resolution'],change.note,stamp))
    return review_detail(user_id,review_id)


def agent_context(user_id,run_id,claim_ref):
    run = get_run(user_id,run_id)
    record = next((r for r in run['records'] if r['claim_ref']==claim_ref),None)
    if record is None:raise PreventionError('Claim not found in this review run',404)
    if run['amendment_state']!='VERIFIED':
        raise PreventionError('Current amendment state needs reconciliation; no fresh investigation can start.',503)
    if claim_ref in run['current_replacements']:
        raise PreventionError('This saved claim was replaced. Open Claim Lineage and use its current version.',409)
    screening = next(r for r in run['report']['records'] if r['claim_ref']==claim_ref)
    model_claim = None
    if record['model_context'] and not screening['superseded']:
        from .config import INR_PER_MODEL_UNIT
        profile = record['model_context'];factor = Decimal(str(INR_PER_MODEL_UNIT))
        model_claim = {'PatientAge':profile['age'],'PatientGender':profile['gender'],
                       'PatientIncome':float(Decimal(profile['annual_income_inr'])/factor),
                       'PatientMaritalStatus':profile['marital_status'],'PatientEmploymentStatus':profile['employment_status'],
                       'ProviderSpecialty':profile['provider_specialty'],'ClaimSubmissionMethod':profile['submission_method'],
                       'ClaimAmount':float(Decimal(record['amount_inr'])/factor),'ClaimType':record['claim_type'],'ClaimDate':record['service_start']}
    from .config import INR_PER_MODEL_UNIT
    payload = {'run_id':run_id,'claim_ref':claim_ref,'method_version':VERSION,'screening':screening,'operational_claim':record,
               'model_claim':model_claim,'inr_per_model_unit':INR_PER_MODEL_UNIT,'history_sha256':run['history_sha256']}
    return {**payload,'content_sha256':digest(payload)}
