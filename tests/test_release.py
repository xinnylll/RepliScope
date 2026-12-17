import copy
from pathlib import Path
import tempfile
import unittest
import numpy as np
from scope.record import load
from scope.compute import Runtime,Expression
from scope.layout import width,B
from publish_live import flow
from release import lower


class TestDistribution(unittest.TestCase):
    def test_only_redundant_predicate_is_lowered(self):
        x=np.arange(50,dtype=float).reshape(10,5)
        raw={'filter':'(referencePopularity != None) & (impact < 10)','series':[{'expr':'np.max(impact)'}]}
        original=copy.deepcopy(raw)
        compiled,proof=lower(raw,x)
        self.assertEqual(raw,original)
        self.assertEqual(compiled["series"],raw["series"])
        self.assertEqual(proof["witnesses"]["referencePopularity"]["predicate_true"],len(x))
        np.testing.assert_array_equal(Runtime(x,99).apply(Expression(compiled["filter"]),x),
                                      np.not_equal(x[:,4],None)&(x[:,1]<10))

    def test_refuse_unproved_changes(self):
        x=np.zeros((6,5))
        x[2,1]=np.nan
        for text in ('impact != None','impact == None','teamsize < 5','field != None'):
            with self.assertRaises(ValueError):lower({'filter':text},x)

    def test_prose_is_paginated(self):
        rows=[dict(status="agrees",subject="Synthetic",paper="a "*4000,code="z"*880+" FINALWORD",evidence=["a","b"])]
        pages=flow({'summary':[]},rows,{},dict())
        self.assertGreater(len(pages),2)
        text=' '.join(row[2] for p in pages for row in p)
        self.assertIn("FINALWORD",text)
        for page in pages:
            for _,y,text,size,font,_ in page:
                self.assertLess(y,778)
                self.assertLessEqual(width(text,size,font),B+.01)

    def test_interval_procedure(self):
        # Probe the installed library using a draw that cannot succeed without replacement.
        np.testing.assert_array_equal(np.random.choice([0.3],4),[0.3]*4)
        with self.assertRaises(ValueError): np.random.choice([0.3],4,replace=False)

