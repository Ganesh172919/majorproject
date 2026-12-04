import unittest
import numpy as np
import pandas as pd
from run_research import BASE, EXTRA, STATE_ZONE, augment, contract, transformer, agreement, count_rules


class ResearchFirewallTests(unittest.TestCase):
    def test_allowlist_and_excluded_mutations(self):
        source=pd.DataFrame({key:[1] for key in BASE})
        source=augment(source,np.random.default_rng(42))
        expected=contract(source,True)
        for key in ['ClaimStatus','ClaimLegitimacy','ClaimID','PatientID','ProviderID','ABHA','Aadhaar','pin_code','state_code','policy_number','tpa_name','hospital_rohini_id']:
            source[key]='SYNTHETIC-EXCLUDED'
        pd.testing.assert_frame_equal(expected,contract(source,True))
        self.assertEqual(list(expected),BASE+EXTRA)
        self.assertEqual(len(STATE_ZONE),36)

    def test_synthetic_generator_is_outcome_independent(self):
        a=pd.DataFrame({key:[1]*40 for key in BASE}); b=a.copy()
        a['ClaimLegitimacy']=0; b['ClaimLegitimacy']=1
        pd.testing.assert_frame_equal(contract(augment(a,np.random.default_rng(7)),True),
            contract(augment(b,np.random.default_rng(7)),True))

    def test_agreement_known_cases(self):
        self.assertEqual(agreement([[0,0,0],[1,1,1]])['fleiss_kappa'],1)
        self.assertAlmostEqual(agreement([[0,0,1],[1,1,0]])['fleiss_kappa'],-1/3)

    def test_rules_follow_actual_chain_trace_contract(self):
        self.assertEqual(dict(count_rules([{'agent':'risk-scorer','details':{'rules_triggered':[
            {'rule':'SPECIALTY_AGE_MISMATCH'},{'rule':'HIGH_VALUE_LOW_INCOME'}]}}])),
            {'SPECIALTY_AGE_MISMATCH':1,'HIGH_VALUE_LOW_INCOME':1})


if __name__=='__main__':unittest.main()
