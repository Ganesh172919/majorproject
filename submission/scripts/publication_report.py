"""Publication-study report sections, derived from the checked aggregate receipt."""
import hashlib
import json


def checked(root):
    path=root/'submission/results/publication_study.json'
    result=json.loads(path.read_text());check=json.loads((path.parent/'publication_study_verification.json').read_text())
    assert check['status']=='passed' and check['result_sha256']==hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def chapter(root):
    study=checked(root);test=study['analysis']['cohorts']['test'];m=test['policies']
    effect=test['paired_effects']['without_rules']['effects']['legitimate_referral_rate']
    return ('12 IEEE Conference Research: Matched Policies and Evidence Integrity',[
        'The conference manuscript focuses on two answerable methods questions: which review gates change workload under identical model evidence, and which evidence errors survive the verifier? This narrows the contribution from a broad classifier survey to auditable agent evaluation. It targets an IEEE conference format; no particular venue, acceptance, page limit or PDF eXpress approval is asserted.',
        'A dated retrospective analysis plan fixes eight routing policies, three single-component contrasts and fifteen controlled fault families. Both 675-row partitions were already inspected in earlier project work. The new plan precedes this analysis computation, not initial access to the labels. All served models, preprocessors and routing code stay fixed; no new patient data or training is introduced.',
        f"The model-only gate refers {m['model_only']['referrals']} test cases (40 positive and one legitimate-labelled); the full policy refers {m['full']['referrals']} (40 positive and 216 legitimate-labelled). Removing rules reduces legitimate referrals by 157; removing uncertainty deferral reduces them by 41. Removing the score-weighted cost proxy changes none. All eight policies retain the forty source positives on this shortcut-prone source. No deployed gate is removed based on these results.",
        f"Two thousand paired class-stratified row bootstraps use seed 20261204. The test rules contrast in legitimate-labelled referral rate is {effect['difference']*100:.2f} percentage points, conditional 95% interval [{effect['ci95'][0]*100:.2f}, {effect['ci95'][1]*100:.2f}]. These intervals condition on fixed labels and models; they omit retraining, source-label error and external-domain uncertainty. Overlapping gate effects cannot be added as independent contributions.",
        'The fault study reuses 24 existing balanced cases and compares an unchecked control, arithmetic checks and the full agent. Nine single-invariant families yield 216 rejected case-family observations under both checked approaches. Balanced attribution changes, text substituted under a valid clause ID, and coordinated score forgery yield 72 accepted corruptions under every checker. This retained negative result distinguishes consistency from source truth. Equal-and-opposite changes to two contributions preserve their sum, so additivity alone cannot authenticate an attribution vector.',
        'Only seventeen clean cases actually plan optional rechecks. For these eligible cases, the full agent rejects changed lineage and marks timeouts or false crossings partial/unverified. A control that never runs that stage gets no defence credit. Each checker accepts all 48 clean controls. Families share cases and are designed interventions, not independent clinical trials or a representative attack distribution.',
        'The public website now displays all twelve grouped intake attributions and a matched-policy results card. It labels the three coherent-evidence blind spots, and rejects unavailable or inconsistent study data. Nine new research unit tests and four new browser scenarios cover arithmetic, denominators, failure construction, download parity, small-screen layout and unavailable data. Appendix E records the checked aggregate tables. Source origin, redistribution permission, blinded clinical explanation quality and independent external claims remain unresolved; publishable methods preparation does not establish clinical SOTA.'
    ])


def appendix(root,d,heading,paragraph,table):
    study=checked(root);cohorts=study['analysis']['cohorts'];v=cohorts['validation']['policies'];t=cohorts['test']['policies']
    heading(d,'Appendix E Matched Publication Study',True)
    p=paragraph(d,'Table 9. Eight fixed policies on identical evidence. Validation N=675 (41 positives); reused test N=675 (40). Ref. counts any non-routine handoff. F1 is source-label referral F1, not clinical accuracy.')
    p.paragraph_format.keep_with_next=True
    labels={'model_only':'Model only','high_rules_only':'High rules only','model_or_high_rule':'Model or high rule','model_or_uncertainty':'Model or uncertainty','full':'Full policy','without_cost_proxy':'Without cost proxy','without_rules':'Without rules','without_uncertainty':'Without uncertainty'}
    table(d,['Policy','Val ref.','Val F1','Test ref.','Test FP','Test F1'],[[label,str(v[k]['referrals']),f"{v[k]['f1']:.4f}",str(t[k]['referrals']),str(t[k]['matrix'][0][1]),f"{t[k]['f1']:.4f}"] for k,label in labels.items()])
    paragraph(d,'The three paired contrasts compare full routing with one gate disabled. There is no test-selected deployment policy. The frozen full policy remains the live agent behavior.')
    p=paragraph(d,'Table 10. Controlled evidence faults. A=accepted corruption, R=rejected, P=partial/unverified, dash=optional stage not exercised. N counts eligible case-family pairs; the nine single-invariant families are grouped.')
    p.paragraph_format.keep_with_next=True
    table(d,['Fault set','N','Unchecked','Arithmetic','Full agent'],[['Single invariant (9)','216','A216','R216','R216'],['Balanced attribution','24','A24','A24','A24'],['Same-ID clause text','24','A24','A24','A24'],['Coordinated forgery','24','A24','A24','A24'],['Optional timeout','17','-','-','P17'],['Changed lineage','17','-','-','R17'],['False crossing','17','-','-','P17']])
    paragraph(d,'Each checker accepts 48 clean observations. Optional faults are eligible for 17/24 cases; other cases are not exercised. Shared cases make pooled success rates or independent binomial confidence intervals inappropriate. Accepted coordinated forgery assumes a compromised trusted source and does not break SHA-256 collision resistance.')
    paragraph(d,'Reproduction: python -m unittest discover -s tests/research -p test_publication_study.py (data-free); python scripts/verify/publication_study.py --verify-only (authorized workbook required); python scripts/verify/verify_publication_study.py (independent aggregate arithmetic and denominator checks). Row caches and case-level scores stay private. No cloud call or retraining occurs.')
