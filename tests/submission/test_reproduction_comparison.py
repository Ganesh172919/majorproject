"""Negative controls for the independent repeated-CV reproduction comparison."""
import csv
from pathlib import Path
import sys,tempfile,unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'submission/scripts'))
from verify_portable_package import compare_cv


class ReproductionComparisonTests(unittest.TestCase):
    def test_duplicate_configuration_cannot_replace_a_missing_fold(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);rows=[{'fold':f,'feature_set':str(c),'model':'fixture','f1':.5} for f in range(25) for c in range(17)]
            self.write(root/'expected.csv',rows)
            self.assertEqual(compare_cv(root/'expected.csv',root/'expected.csv'),0)
            rows[-1]=dict(rows[0]);self.write(root/'actual.csv',rows)
            with self.assertRaisesRegex(ValueError,'coverage'):compare_cv(root/'expected.csv',root/'actual.csv')

    def test_changed_or_nonfinite_metric_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);rows=[{'fold':f,'feature_set':str(c),'model':'fixture','f1':.5} for f in range(25) for c in range(17)]
            self.write(root/'expected.csv',rows)
            for value in [.75,float('nan')]:
                rows[-1]['f1']=value;self.write(root/'actual.csv',rows)
                with self.assertRaisesRegex(ValueError,'numeric result'):compare_cv(root/'expected.csv',root/'actual.csv')

    @staticmethod
    def write(path,rows):
        with path.open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=['fold','feature_set','model','f1']);writer.writeheader();writer.writerows(rows)


if __name__=='__main__':unittest.main()
