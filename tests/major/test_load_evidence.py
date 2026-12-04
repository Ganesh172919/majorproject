"""A valid digest cannot excuse mixed-up concurrent claim evidence."""
import importlib.util
from pathlib import Path
import unittest
from copy import deepcopy
from test_evidence_agent import CLAIM,assessment,EvidenceInvestigator

path=Path(__file__).resolve().parents[2]/'scripts/load/run_load_test.py'
spec=importlib.util.spec_from_file_location('major_load_contract',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class LoadEvidenceTests(unittest.TestCase):
    def test_model_unit_input_binding_survives_the_inr_boundary(self):
        data=EvidenceInvestigator(lambda c,t:assessment(c)).run(CLAIM)
        submitted={**CLAIM,'ClaimAmount':CLAIM['ClaimAmount']*83,'PatientIncome':CLAIM['PatientIncome']*83,'Cluster':3}
        self.assertEqual(module.major_packet_status(data,submitted,83),'verified')
        submitted['PatientAge']=46
        with self.assertRaisesRegex(ValueError,'another claim'):module.major_packet_status(data,submitted,83)

    def test_tampered_content_is_rejected_under_http_200(self):
        data=EvidenceInvestigator(lambda c,t:assessment(c)).run(CLAIM)
        submitted={**CLAIM,'ClaimAmount':CLAIM['ClaimAmount']*83,'PatientIncome':CLAIM['PatientIncome']*83}
        altered=deepcopy(data);altered['recommendation']['route']='ESCALATE_TO_SIU'
        with self.assertRaisesRegex(ValueError,'differs'):module.major_packet_status(altered,submitted,83)
        altered=deepcopy(data);altered['proof']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'digest'):module.major_packet_status(altered,submitted,83)


if __name__=='__main__':unittest.main()
