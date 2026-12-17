import unittest
import numpy as np
from scope.compute import Expression, Runtime, validate


class MathTests(unittest.TestCase):
    def setUp(self):
        self.x=np.array([[2.,3.,4.,5.,6.],[2.,7.,3.,1.,4.],[8.,5.,4.,6.,9.]])
        self.r=Runtime(self.x,22)

    def test_preserve_groups_and_reference(self):
        v=self.x[:2]
        self.assertAlmostEqual(self.r.apply(Expression('np.sum(impact)'),v),10.)
        self.assertAlmostEqual(self.r.apply(Expression('np.max(all_teamsize)'),v),8.)
        self.assertEqual(self.r.apply(Expression('(impact >= 3) & (impact < 6)'),v).tolist(),[True,False])

    def test_ranks(self):
        q=np.array([1.,3.,3.,5.])
        values=self.r.percentileofscore(q,np.array([0,1.,2,3.,5.,7.]))
        np.testing.assert_allclose(values,[0.,25.,25.,62.5,100.,100.])

    def test_bad_expression_is_refused(self):
        for expr in ['__import__("sys")','np.save(1,2)','np.__dict__','impact[0]',
                     'np.mean(impact,out=impact)','np.resize(impact,10000000)','[x for x in impact]',
                     'np.sum(impact, 2, 3, impact)','42','sample(impact,1)']:
            with self.subTest(expr=expr),self.assertRaises(ValueError):
                Expression(expr)

    def test_sample_is_same_for_every_group(self):
        q=self.r.apply(Expression('sample(all_impact,2)'),self.x[:2])
        s=self.r.apply(Expression('sample(all_impact,2)'),self.x[2:])
        np.testing.assert_array_equal(q,s)
        self.assertEqual(len(np.unique(q)),2)

