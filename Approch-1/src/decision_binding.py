"""Bind a decision response to its consumed inputs without echoing credentials."""
import hashlib
import json

CLAIM_FIELDS=('ClaimAmount','ClaimDate','PatientAge','PatientGender','PatientIncome',
 'PatientMaritalStatus','PatientEmploymentStatus','ProviderSpecialty','ClaimType','ClaimSubmissionMethod','Cluster')
OPTION_DEFAULTS={'decision_provider':'openrouter','decision_model_id':None,'decision_focus':'screening',
 'decision_evidence_scope':'quick','decision_allow_backup':False,'agent_reasoning':'local','claim_id':None}

def decision_request_binding(claim,options):
    payload={'claim':{key:claim[key] for key in CLAIM_FIELDS},
             'options':{key:options.get(key,default) for key,default in OPTION_DEFAULTS.items()}}
    text=json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)
    return {'schema_version':'decision-request-v1','canonical_request':text,
            'sha256':hashlib.sha256(text.encode()).hexdigest()}
