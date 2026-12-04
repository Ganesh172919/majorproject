"""Exercise the production Pydantic definitions without starting model services."""
import ast
from datetime import date
from pathlib import Path
from typing import Literal, Optional
import unittest
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

ROOT=Path(__file__).resolve().parents[2]
tree=ast.parse((ROOT/'Approch-1/webapp/app.py').read_text(encoding='utf-8'))
definitions=[node for node in tree.body if isinstance(node,ast.ClassDef) and node.name in {'ClaimInput','CustomDecisionInput'}]
scope={**globals(),'IndiaMetadata':dict}
exec(compile(ast.Module(body=definitions,type_ignores=[]),'production-intake-schemas','exec'),scope)
ClaimInput=scope['ClaimInput'];CustomDecisionInput=scope['CustomDecisionInput']
CLAIM=dict(ClaimAmount=1000.,ClaimDate='2024-03-15',PatientAge=45,PatientGender='F',PatientIncome=75000.,
 PatientMaritalStatus='Married',PatientEmploymentStatus='Employed',ProviderSpecialty='General Practice',
 ClaimType='Routine',ClaimSubmissionMethod='Online',Cluster=0)

class ExplicitIntakeTests(unittest.TestCase):
    def test_cached_cloud_answer_is_reported_as_cached(self):
        node=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='decision_stage_status')
        namespace={'Dict':dict,'Any':object}
        exec(compile(ast.Module(body=[node],type_ignores=[]),'production-stage-status','exec'),namespace)
        for source in ['cached_decisions','cached_llm']:
            self.assertEqual(namespace['decision_stage_status']({'decision_source':source}),'CACHED')

    def test_empty_public_context_cannot_create_demo_patient(self):
        for schema in [ClaimInput,CustomDecisionInput]:
            with self.subTest(schema=schema.__name__),self.assertRaises(ValidationError):schema.model_validate({})

    def test_every_consumed_field_is_required(self):
        for field in CLAIM:
            with self.subTest(field=field),self.assertRaises(ValidationError) as caught:
                CustomDecisionInput.model_validate({k:v for k,v in CLAIM.items() if k!=field})
            self.assertTrue(any(row['loc']==(field,) and row['type']=='missing' for row in caught.exception.errors()))

    def test_explicit_complete_control_preserves_all_values(self):
        for schema in [ClaimInput,CustomDecisionInput]:
            value=schema.model_validate(CLAIM).model_dump()
            self.assertEqual({key:value[key] for key in CLAIM},CLAIM)

    def test_outcomes_and_entity_identifiers_are_rejected(self):
        for field in ['ClaimStatus','ClaimLegitimacy','ClaimID','PatientID','ProviderID']:
            with self.subTest(field=field),self.assertRaises(ValidationError):
                CustomDecisionInput.model_validate({**CLAIM,field:'untrusted source'})

if __name__=='__main__':unittest.main()
