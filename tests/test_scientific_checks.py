import sys,unittest
from pathlib import Path
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from run_sampled_benchmark import stable_l2,UnsupervisedUMAP
from unittest.mock import patch
class ScientificChecks(unittest.TestCase):
 def test_tiny_physical_flux_normalizes(self):
  X=np.array([[3e-19,4e-19],[3e-14,4e-14]])
  np.testing.assert_allclose(stable_l2(X),[[.6,.8],[.6,.8]])
 def test_umap_does_not_receive_class_labels(self):
  X=np.arange(80,dtype=float).reshape(20,4);y=np.arange(20)%2
  with patch('run_sampled_benchmark.UMAP') as constructor:
   constructor.return_value._supervised=False
   UnsupervisedUMAP().fit(X,y)
   constructor.return_value.fit.assert_called_once()
   args,kwargs=constructor.return_value.fit.call_args
   self.assertEqual(len(args),1);self.assertNotIn('y',kwargs)
   np.testing.assert_array_equal(args[0],X)
 def test_zero_spectrum_rejected(self):
  with self.assertRaises(ValueError):stable_l2(np.zeros((1,41)))
 def test_output_predictions_have_complete_paired_folds(self):
  d=pd.read_csv(ROOT/'results/sampled_benchmark/heldout_predictions.csv',dtype={'source_id':str})
  self.assertTrue(np.isfinite(d.probability).all());self.assertTrue(d.probability.between(0,1).all())
  for task,g in d.groupby('task'):
   reference=None
   for _,h in g.groupby(['representation','positive_training_fraction']):
    self.assertFalse(h.source_id.duplicated().any())
    pairs=set(zip(h.source_id,h.fold))
    if reference is None:reference=pairs
    self.assertEqual(reference,pairs)
 def test_group_membership_is_disjoint(self):
  d=pd.read_csv(ROOT/'results/sampled_benchmark/features_and_labels.csv',dtype={'source_id':str})
  self.assertFalse(d.source_id.duplicated().any());self.assertEqual(set(d.group),{'catalogue_cv','wd_candidate','low_pwd_control'})
if __name__=='__main__':unittest.main()
