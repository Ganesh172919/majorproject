"""Semantic checks for categorical contracts and TabM probability aggregation."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Approch-2-DL/scripts'))
try:
    from modern_tabm import unpack_features,predict
    import numpy as np
    import torch
    AVAILABLE=True
except ModuleNotFoundError:
    AVAILABLE=False


@unittest.skipUnless(AVAILABLE,'Install the hash-pinned modern baseline dependencies')
class ModernBaselineTests(unittest.TestCase):
    def test_native_categories_preserve_frozen_information(self):
        x=np.array([[1.5,1,0,0,1,0],[-2.,0,1,1,0,0]],dtype='float32')
        numeric,cats=unpack_features(x,1,[2,3])
        np.testing.assert_array_equal(numeric.numpy(),x[:,:1])
        np.testing.assert_array_equal(cats.numpy(),[[0,1],[1,0]])

    def test_unknown_category_cannot_silently_map_to_first_category(self):
        with self.assertRaisesRegex(ValueError,'Unknown or invalid category'):
            unpack_features(np.array([[1.,0.,0.]],dtype='float32'),1,[2])

    def test_multihot_category_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'Unknown or invalid category'):
            unpack_features(np.array([[1.,1.,1.]],dtype='float32'),1,[2])

    def test_unconsumed_feature_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'dimensions'):
            unpack_features(np.array([[1.,1.,0.,7.]],dtype='float32'),1,[2])

    def test_inference_averages_probabilities_and_batches_all_rows(self):
        class KnownMemberScores(torch.nn.Module):
            def forward(self,numeric,categorical):
                return torch.tensor([-4.,1.]).view(1,2,1).expand(len(numeric),-1,-1)
        actual=predict(KnownMemberScores(),torch.zeros((513,1)),torch.zeros((513,1),dtype=torch.long))
        expected=float(torch.tensor([-4.,1.]).sigmoid().mean())
        np.testing.assert_allclose(actual,np.full(513,expected),atol=1e-7)
        self.assertGreater(abs(expected-float(torch.tensor(-1.5).sigmoid())),.1)


if __name__=='__main__':unittest.main()
