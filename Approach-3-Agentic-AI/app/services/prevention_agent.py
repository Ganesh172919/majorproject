"""Bounded review planner: saved operational tools, consistency critic and optional model tools."""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
import time
import math
from .evidence_agent import EvidenceError, EvidenceInvestigator, canonical, digest, require
from ..money import INR_PER_MODEL_UNIT

SEVERITIES={'INVOICE_REUSE':'HIGH','REPEATED_SERVICE':'MEDIUM','OVERLAPPING_ADMISSION':'MEDIUM',
            'LINE_TOTAL_MISMATCH':'HIGH','OVER_INVOICE':'HIGH','OUTSIDE_COVERAGE_DATES':'MEDIUM','PEER_AMOUNT_OUTLIER':'MEDIUM'}
MODEL_FIELDS={'ClaimAmount','PatientIncome','PatientAge','PatientGender','PatientMaritalStatus','PatientEmploymentStatus',
              'ProviderSpecialty','ClaimType','ClaimSubmissionMethod','ClaimDate'}


def verify_context(context,run_id,claim_ref):
    require(isinstance(context,dict),'Missing saved review context')
    payload={k:v for k,v in context.items() if k!='content_sha256'}
    require(context.get('content_sha256')==digest(payload),'Saved evidence digest differs')
    require(context.get('run_id')==run_id and context.get('claim_ref')==claim_ref and context.get('method_version')=='prepayment-review-v1','Wrong saved review context')
    report=context.get('screening',{});claim=context.get('operational_claim',{})
    require(report.get('claim_ref')==claim_ref and claim.get('claim_ref')==claim_ref and report.get('requires_human_review') is True,'Claim binding differs')
    require(report.get('superseded') is False,'Superseded claims cannot start a fresh investigation')
    findings=report.get('findings');require(isinstance(findings,list) and len(findings)<=7,'Invalid tool findings')
    codes=[]
    for row in findings:
        code=row.get('code');require(code in SEVERITIES and row.get('severity')==SEVERITIES[code],'Unknown screening method')
        require(row.get('id')==digest([claim_ref,code])[:16] and isinstance(row.get('evidence'),dict),'Finding binding differs')
        require(isinstance(row.get('verification_step'),str) and row['verification_step'] and isinstance(row.get('alternative_explanations'),list),'Missing review action')
        codes.append(code)
    require(len(set(codes))==len(codes),'Repeated finding codes')
    expected='P2' if any(r['severity']=='HIGH' for r in findings) else 'P3' if findings else 'P4'
    require(report.get('priority')==expected,'Priority differs from the recorded evidence')
    amount=Decimal(claim['amount_inr']);require(amount.is_finite() and amount>=0 and Decimal(report['amount_inr'])==amount,'Invalid operational amount')
    for finding in findings:
        code=finding['code'];e=finding['evidence']
        if code=='LINE_TOTAL_MISMATCH':
            computed=sum((Decimal(i['quantity'])*Decimal(i['unit_price_inr'])-Decimal(i['discount_inr'])+Decimal(i['tax_inr']) for i in claim['claimed_items']),Decimal('0'))
            require(computed!=amount and Decimal(e['calculated_inr'])==computed and Decimal(e['claimed_inr'])==amount and Decimal(e['difference_inr'])==amount-computed,'Line total evidence differs')
        elif code=='OVER_INVOICE':
            invoice=Decimal(claim['invoice_total_inr'])
            require(amount>invoice and Decimal(e['invoice_total_inr'])==invoice and Decimal(e['difference_inr'])==amount-invoice,'Invoice ceiling evidence differs')
    model=context.get('model_claim')
    if model is not None:
        require(isinstance(model,dict) and set(model)==MODEL_FIELDS,'Model input allowlist differs')
        require(model['ClaimDate']==claim['service_start'] and model['ClaimType']==claim['claim_type'],'Model service context differs')
        factor=Decimal(str(context.get('inr_per_model_unit')))
        require(factor.is_finite() and factor==Decimal(str(INR_PER_MODEL_UNIT)),'Invalid model money mapping')
        profile=claim.get('model_context')
        require(isinstance(profile,dict),'Missing model context')
        require(math.isclose(model['ClaimAmount'],float(amount/factor),rel_tol=1e-12,abs_tol=1e-10) and
                math.isclose(model['PatientIncome'],float(Decimal(profile['annual_income_inr'])/factor),rel_tol=1e-12,abs_tol=1e-10),'Model amount context differs')
        for source,target in {'age':'PatientAge','gender':'PatientGender','marital_status':'PatientMaritalStatus',
                              'employment_status':'PatientEmploymentStatus','provider_specialty':'ProviderSpecialty','submission_method':'ClaimSubmissionMethod'}.items():
            require(model[target]==profile[source],'Model demographic context differs')
    return context


class PreventionInvestigator:
    def __init__(self,context_tool,model_tool,clock=time.monotonic):
        self.context_tool=context_tool;self.model_tool=model_tool;self.clock=clock

    def run(self,run_id,claim_ref):
        started=self.clock();calls=1
        try:context=verify_context(deepcopy(self.context_tool(run_id,claim_ref,4.)),run_id,claim_ref)
        except (ValueError,KeyError,TypeError,ArithmeticError) as exc:raise EvidenceError('Saved review context is malformed') from exc
        require(self.clock()-started<12,'Review admission budget exhausted')
        trace=[{'tool':'saved_operational_screen','status':'VERIFIED','purpose':'Load owner-scoped saved checks, related-claim references and review evidence'},
               {'tool':'evidence_critic','status':'VERIFIED','purpose':'Check source-content digest, claim binding, method roster, priority and exact invoice arithmetic'}]
        model_result=None
        if context.get('model_claim') is not None:
            def bounded_tool(claim,timeout):
                nonlocal calls
                remaining=12-(self.clock()-started)
                require(remaining>0 and calls<4,'Review admission budget exhausted')
                calls+=1
                return self.model_tool(claim,min(timeout,remaining))
            model_result=EvidenceInvestigator(bounded_tool,self.clock).run(context['model_claim'])
            trace.append({'tool':'trained_intake_investigator','status':model_result['status'].upper(),
                          'purpose':'Actual frozen-model score, grouped TreeSHAP, empirical sets and conditional numerical rechecks'})
        else:
            trace.append({'tool':'trained_intake_investigator','status':'NOT_ASSESSED','purpose':'Full model context was not supplied; no demographic values or score were invented'})
        require(self.clock()-started<=12,'Review admission budget exhausted')
        # The claim can be amended while model tools run. Read current owner
        # state again before publishing a recommendation from the saved snapshot.
        remaining=12-(self.clock()-started)
        require(remaining>0,'Review admission budget exhausted')
        calls+=1
        try:current=verify_context(deepcopy(self.context_tool(run_id,claim_ref,min(4.,remaining))),run_id,claim_ref)
        except (ValueError,KeyError,TypeError,ArithmeticError) as exc:raise EvidenceError('Saved review context changed before handoff') from exc
        require(current['content_sha256']==context['content_sha256'],'Saved review context changed before handoff')
        require(self.clock()-started<=12,'Review admission budget exhausted')
        trace.append({'tool':'active_claim_recheck','status':'VERIFIED',
            'purpose':'Recheck authentication and current amendment state after model work, before handoff'})
        findings=context['screening']['findings']
        rationale=[{'finding_id':r['id'],'method':r['code'],'observation':r['observation'],
                    'evidence_paths':[f'/context/screening/findings/{i}/evidence'],
                    'alternative_explanations':r['alternative_explanations'],'next_step':r['verification_step']} for i,r in enumerate(findings)]
        route='PRIORITY_REVIEW' if findings else 'STANDARD_REVIEW'
        if model_result and model_result['recommendation']['route']=='ESCALATE_TO_SIU':route='SPECIALIST_REVIEW'
        trace.append({'tool':'review_planner','status':'COMPLETE','purpose':'Create document-verification actions with human review; no payment or fraud adjudication'})
        result={'schema_version':'prevention-agent-v1','status':'operational_only' if model_result is None else model_result['status'],
                'engine':'bounded local evidence tools; no LLM call','context':context,'rationale':rationale,
                'model_investigation':model_result,'recommendation':{'route':route,'requires_human_review':True},
                'trace':trace,'budget':{'tool_calls':calls,'maximum_tool_calls':5,'maximum_model_calls':3,'elapsed_admission_budget_seconds':12},
                'limitations':['Self-consistency is not source authentication, policy entailment or clinical truth.',
                               'Operational linkage references stay outside the model feature vector.',
                               'The INR/model-unit factor is a demonstration mapping; model scores do not validate real-world fraud.',
                               'Timeouts bound socket I/O and call admission; they are not a hard real-time slow-stream guarantee.']}
        value=canonical(result)
        result['proof']={'algorithm':'SHA-256','canonical_payload':value,'sha256':hashlib.sha256(value.encode()).hexdigest()}
        return result
