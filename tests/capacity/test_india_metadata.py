"""Metadata validation/persistence and feature isolation on disposable SQLite."""
from pathlib import Path
from contextlib import closing
import sys
import tempfile
import unittest
from pydantic import ValidationError
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Approch-1'))
from src import database as db
from src.india_metadata import IndiaMetadata, METADATA_COLUMNS, STATE_CODES
from src.preprocessor import transform_single_claim


class IndiaMetadataTests(unittest.TestCase):
    def test_validation_minimises_fields(self):
        self.assertEqual(len(STATE_CODES), 36)
        for data in ({'pin_code': '012345'}, {'pin_code': '12345'}, {'state_code': 'IN-XX'},
                     {'abha_number': 'SYNTHETIC'}, {'policy_number': 'SYNTHETIC'}, {'tpa_name': 'x' * 81}):
            with self.assertRaises(ValidationError): IndiaMetadata.model_validate(data)
        self.assertEqual(IndiaMetadata(tpa_name='  Synthetic TPA  ', pin_code='580001').tpa_name, 'Synthetic TPA')

    def test_nullable_migration_persistence_and_invariant_features(self):
        with tempfile.TemporaryDirectory() as directory:
            previous = db.DATABASE_PATH
            db.DATABASE_PATH = str(Path(directory) / 'disposable.db')
            try:
                db.init_db(); db.init_db()
                user = db.create_user_account(username='metadata_fixture', full_name='Synthetic Reviewer',
                    email='metadata@example.invalid', password='SyntheticOnly123', role='Fixture', sign_in=False)
                claim = dict(ClaimAmount=1000, PatientIncome=65000, PatientAge=45, PatientGender='F',
                    PatientMaritalStatus='Married', PatientEmploymentStatus='Employed', ProviderSpecialty='Cardiology',
                    ClaimType='Routine', ClaimSubmissionMethod='Online', ClaimDate='2024-03-15', Cluster=0)
                metadata = dict(claim_mode='Cashless', policy_type='Family floater', tpa_name='Synthetic TPA',
                    hospital_network_status='Network', state_code='IN-KA', pin_code='580001')
                enriched = {**claim, 'india_metadata': metadata}
                np.testing.assert_array_equal(transform_single_claim(claim), transform_single_claim(enriched))
                identifier = db.save_claim(enriched, user_id=user['id'])
                with closing(db.get_connection()) as connection:
                    saved = dict(connection.execute('SELECT * FROM claims WHERE id=?', (identifier,)).fetchone())
                self.assertEqual({field: saved[field] for field in METADATA_COLUMNS}, metadata)
                blank_id = db.save_claim(claim, user_id=user['id'])
                with closing(db.get_connection()) as connection:
                    saved_blank = dict(connection.execute('SELECT * FROM claims WHERE id=?', (blank_id,)).fetchone())
                self.assertTrue(all(saved_blank[field] is None for field in METADATA_COLUMNS))
            finally:
                db.DATABASE_PATH = previous


if __name__ == '__main__': unittest.main()
