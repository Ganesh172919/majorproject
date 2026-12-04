"""Bounded local evidence investigator. No LLM, arbitrary tools or model loading.

Reason nodes reference measured evidence; they are explanations of a model and
study rules, never clinical findings. Hashes identify content, not trusted identity.
"""
from copy import deepcopy
import hashlib
import json
import math
import re
import time

MAX_TOOL_CALLS = 3
MAX_SECONDS = 12.0
FIELDS = {'ClaimAmount','PatientIncome','PatientAge','ClaimYear','ClaimMonth','ClaimDayOfWeek',
          'PatientGender','ProviderSpecialty','PatientMaritalStatus','PatientEmploymentStatus','ClaimType','ClaimSubmissionMethod'}
ROUTES = ('ROUTINE_REVIEW','MANUAL_REVIEW','ESCALATE_TO_SIU')


class EvidenceError(RuntimeError):
    pass


class SourceChanged(EvidenceError):
    pass


class AuthenticationRequired(EvidenceError):
    pass


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def number(value,low=-math.inf,high=math.inf):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low<=value<=high:
        raise EvidenceError('Invalid numerical evidence')
    return float(value)


def require(condition,message):
    if not condition:raise EvidenceError(message)


def verify_assessment(data,claim):
    """Verify exact decisions and bounded rounding residuals, not real-world truth."""
    try:
        require(data['claim']==claim,'Assessment belongs to a different input')
        require(data['requires_human_review'] is True,'Human-review constraint is missing')
        require(data['score_is_validated_probability'] is False,'Unsupported probability claim')
        p=number(data['decision_score'],0,1);raw=number(data['raw_decision_score'],0,1)
        threshold=number(data['decision_threshold'],0,1)
        require(type(data['model_flag']) is bool and data['model_flag']==(p>=threshold),'Threshold decision does not reproduce')
        require(abs(number(data['probability'],0,1)-p)<=5.01e-7,'Display score does not match decision score')
        require(abs(number(data['raw_probability'],0,1)-raw)<=5.01e-7,'Raw display score does not reproduce')
        model=data['model'];require(model['feature_count']==28,'Wrong intake feature contract')
        require(model['calibration_served'] in ('raw','isotonic'),'Unknown score transformation')
        fingerprints=model['artifact_sha256']
        require(set(fingerprints)=={'XGBoost.joblib','preprocessor.joblib'},'Missing model lineage')
        require(all(re.fullmatch('[a-f0-9]{64}',v or '') for v in [*fingerprints.values(),model['audit_sha256']]),'Invalid artifact lineage')
        if model['calibration_served']=='raw':require(abs(p-raw)<1e-12,'Raw score transformation is inconsistent')
        shap=data['treeshap'];rows=shap['fields']
        require({r['field'] for r in rows}==FIELDS and len(rows)==len(FIELDS),'Invalid or duplicated attribution fields')
        total=number(shap['base_log_odds'])+sum(number(r['log_odds']) for r in rows)
        margin=number(shap['margin_log_odds'])
        require(abs(total-margin)<=.002 and number(shap['additivity_error'],0)<=1e-4,'Attributions do not reconstruct the model margin')
        sigmoid=1/(1+math.exp(-max(-700,min(700,margin))))
        require(abs(sigmoid-raw)<=2e-5,'Attribution margin does not match the raw model score')
        c=data['conformal']
        require(c['coverage_guarantee'] is False and c['filled_from_argmax'] is False,'Unsupported uncertainty guarantee')
        if c['available']:
            alpha=number(c['alpha'],0,1);require(0<alpha<1,'Invalid uncertainty level')
            q=c['quantiles'];q0=number(q['0'],0,1);q1=number(q['1'],0,1)
            labels=[name for name,keep in [('Legitimate',p<=q0),('Fraud',1-p<=q1)] if keep]
            require(c['labels']==labels and c['empty']==(len(labels)==0) and c['ambiguous']==(len(labels)!=1),'Prediction-set membership does not reproduce')
        else:require(c['labels']==[],'Unavailable sets cannot contain labels')
        route=data['route']['route'];require(route in ROUTES,'Invalid review route')
        if not c['available'] or c['ambiguous']:require(route!='ROUTINE_REVIEW','Uncertainty requires manual review')
        clauses=data['policy_evidence']['clauses'];ids=[c['chunk_id'] for c in clauses]
        require(len(ids)==len(set(ids)) and len(ids)<=32,'Invalid policy evidence inventory')
        require(all(re.fullmatch(r'[A-Z]{3}-\d+(?:\.\d+)*',i) for i in ids),'Invalid policy references')
        require(all(set(r['policy_refs'])<=set(ids) for r in data['rules']['fired']),'Screening rule cites unavailable evidence')
        require(all(re.fullmatch(r'[RD]\d{2}',r['id']) and r['severity'] in ('LOW','MEDIUM','HIGH') for r in data['rules']['fired']),'Invalid study-rule identity')
        cfs=data['counterfactuals']
        require(len(cfs)==2 and {c['field'] for c in cfs}=={'ClaimAmount','PatientIncome'},'Incomplete counterfactual search')
        for cf in cfs:
            require(type(cf['found']) is bool and cf['value_precision']==2 and cf['search_points']==401,'Invalid counterfactual search contract')
            if cf['found']:
                value=number(cf['value'],0)
                require(abs(value-round(value,2))<1e-8,'Candidate is not display-safe')
        return {'score':p,'threshold':threshold,'raw_score':raw,'margin_residual':abs(total-margin)}
    except (KeyError,TypeError,ValueError,OverflowError,AttributeError) as exc:
        raise EvidenceError('Required model evidence is malformed') from exc


def resolve_pointer(value,pointer):
    require(pointer.startswith('/'),'Invalid evidence reference')
    for token in pointer[1:].split('/'):
        token=token.replace('~1','/').replace('~0','~')
        value=value[int(token)] if isinstance(value,list) else value[token]
    return value


class EvidenceInvestigator:
    def __init__(self,tool,clock=time.monotonic):
        self.tool=tool;self.clock=clock

    def run(self,claim):
        claim=deepcopy(claim)
        started=self.clock();trace=[];calls=0
        def call(candidate,label):
            nonlocal calls
            remaining=MAX_SECONDS-(self.clock()-started)
            require(calls<MAX_TOOL_CALLS and remaining>0,'Investigation budget exhausted')
            calls+=1;t0=self.clock()
            entry={'step':len(trace)+1,'role':'model-evidence' if calls==1 else 'counterfactual-reviewer',
                   'tool':'intake_assessment','purpose':label,'status':'RUNNING'}
            trace.append(entry)
            try:
                result=self.tool(deepcopy(candidate),min(5.,remaining))
                require(self.clock()-started<=MAX_SECONDS,'Investigation deadline exceeded')
                verify_assessment(result,candidate)
                entry.update(status='VERIFIED',output_sha256=digest(result))
                return result
            except EvidenceError:
                entry['status']='UNAVAILABLE'
                raise
            except Exception as exc:
                entry['status']='UNAVAILABLE'
                raise EvidenceError('A required tool response could not be verified') from exc
            finally:entry['elapsed_ms']=round((self.clock()-t0)*1000,3)
        assessment=call(claim,'Collect intake score, TreeSHAP, empirical uncertainty, rules and study-policy evidence')
        checks=verify_assessment(assessment,claim)
        projection={key:deepcopy(assessment[key]) for key in ('model','decision_score','raw_decision_score','decision_threshold',
                    'probability','model_flag','conformal','treeshap','counterfactuals','rules','policy_evidence')}
        evidence={'assessment':projection,'counterfactual_rechecks':[],'claim_sha256':digest(claim),
                  'money_unit':'unspecified workbook model units; INR is a separate demo presentation mapping'}
        reasons=[{'id':'MODEL','kind':'model','summary':f"Intake XGBoost score {checks['score']:.6f} against validation threshold {checks['threshold']:.6f}.",
                  'evidence_refs':['/assessment/decision_score','/assessment/decision_threshold']},
                 {'id':'XAI','kind':'attribution','summary':'Grouped exact TreeSHAP reconstructs the raw model log-odds within display-rounding tolerance; attribution is not causation.',
                  'evidence_refs':['/assessment/treeshap']},
                 {'id':'UNCERTAINTY','kind':'uncertainty','summary':'Empirical prediction sets preserve empty and ambiguous sets. Reused validation supplies no independent coverage guarantee.',
                  'evidence_refs':['/assessment/conformal']}]
        reflection=assessment['conformal'].get('ambiguous',True) or assessment['model_flag'] or bool(assessment['rules']['fired'])
        candidates=[c for c in assessment['counterfactuals'] if c['found']]
        trace.append({'step':len(trace)+1,'role':'planner','tool':'reflect','status':'COMPLETE',
                      'decision':'RECHECK' if reflection and candidates else 'HANDOFF',
                      'reason':'Uncertainty, model referral or a study-rule signal warrants candidate rechecks.' if reflection else 'No escalation signal; no extra model calls required.'})
        partial=not assessment['conformal']['available']
        if reflection:
            for cf in candidates:
                changed={**claim,cf['field']:cf['value']}
                row={'field':cf['field'],'candidate_value':cf['value'],'verified':False}
                try:
                    result=call(changed,'Independently rescore the displayed candidate value')
                    if result['model']!=assessment['model'] or result['decision_threshold']!=assessment['decision_threshold']:
                        raise SourceChanged('Model or calibration source changed during investigation')
                    require(result['model_flag']!=assessment['model_flag'],'Displayed candidate does not cross the threshold')
                    row.update(verified=True,decision_score=result['decision_score'],threshold=result['decision_threshold'])
                except (SourceChanged,AuthenticationRequired):raise
                except EvidenceError:partial=True
                evidence['counterfactual_rechecks'].append(row)
        for index,rule in enumerate(assessment['rules']['fired']):
            refs=[f'/assessment/rules/fired/{index}']
            refs += [f'/assessment/policy_evidence/clauses/{j}' for j,c in enumerate(assessment['policy_evidence']['clauses']) if c['chunk_id'] in rule['policy_refs']]
            reasons.append({'id':f"RULE-{rule['id']}",'kind':'study-rule',
                'summary':f"Study screening rule {rule['id']} fired ({rule['severity']}); cited local clauses are available, not externally validated insurance policy.",'evidence_refs':refs})
        if evidence['counterfactual_rechecks']:
            reasons.append({'id':'CF','kind':'sensitivity','summary':'Only independently verified displayed changes count as threshold crossings; numerical changes are not clinical interventions.',
                            'evidence_refs':['/counterfactual_rechecks']})
        for reason in reasons:
            for ref in reason['evidence_refs']:resolve_pointer(evidence,ref)
        route=assessment['route']['route']
        if partial and route=='ROUTINE_REVIEW':route='MANUAL_REVIEW'
        trace.append({'step':len(trace)+1,'role':'evidence-critic','tool':'verify_references_and_handoff','status':'PARTIAL' if partial else 'VERIFIED'})
        output={'schema_version':'major-evidence-agent-v1','status':'partial' if partial else 'verified',
            'engine':'bounded deterministic planner with model tools; no LLM call',
            'recommendation':{'route':route,'requires_human_review':True,'score':checks['score'],'threshold':checks['threshold']},
            'reasoning':reasons,'evidence':evidence,'trace':trace,
            'verification':{'critical_evidence_valid':True,'all_reason_references_resolve':True,
                'treeshap_margin_residual':checks['margin_residual'],'counterfactuals_verified':sum(r['verified'] for r in evidence['counterfactual_rechecks']),
                'counterfactuals_attempted':len(evidence['counterfactual_rechecks'])},
            'budget':{'tool_calls':calls,'maximum_tool_calls':MAX_TOOL_CALLS,'elapsed_admission_budget_seconds':MAX_SECONDS,
                      'per_tool_io_timeout_seconds':5.0,
                      'elapsed_ms':round((self.clock()-started)*1000,3)},
            'limitations':['Unknown clinical provenance and label shortcuts limit external accuracy.',
                'Citation membership and arithmetic consistency do not prove clinical truth or policy entailment.',
                'Model scores are not validated fraud probabilities. No automatic approval, denial or payment.']}
        proof=canonical(output)
        output['proof']={'algorithm':'SHA-256','canonical_payload':proof,'sha256':hashlib.sha256(proof.encode()).hexdigest(),
            'scope':'Content integrity of the model-unit investigation, excluding gateway presentation metadata; not identity attestation or explanation truth.'}
        return output
