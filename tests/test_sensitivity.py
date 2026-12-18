"""Pre-run fixtures are unrelated to the paper, with no publication or provider required."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scope.record import Record
from sensitivity import experiment as exp


def example():
    rows = np.array([[t,c,0,2+c,4] for t in [1,2,3] for c in [1,2,3,4]],dtype=float)
    fixed = dict(group="teamsize",start=1,stop=3,filter="True",expr="np.mean(referenceAge)",
                 bands=[dict(label="0-50",where="impact <= 2"),dict(label="50-100",where="impact > 2")])
    common = dict(captions={"a":"fixture"},fixed_design=fixed)
    return dict(source=common,archive=dict(common,earlier_proposal="fixture")),rows,fixed,13


def specification(expr):
    return dict(rationale="synthetic test",tests=[
        dict(name="fixture",expr=expr,units="years",basis="fixture documentation")])


class Dummy:
    def __init__(self):
        self.calls=[]

    def ask(self, prompt, payload, label, max_tokens):
        self.calls.append((label,payload))
        if label.endswith("_plan"):
            return specification("np.min(referenceAge)" if label.startswith("source") else "np.max(referenceAge)")
        if label.endswith("_query"):
            return dict(observation="fixture",purpose="no more tests",sql="")
        return dict(answer="fixture",findings=[],limitations=[])


class Sensitivity(unittest.TestCase):
    def test_different_plans_and_identical_original(self):
        _,arr,fixed,seed = example()
        trial = exp.measure(arr,fixed,seed,specification("np.sum(impact)"))
        self.assertEqual(len(trial["rows"]),6)
        self.assertEqual([p["v1"] for p in trial["rows"]],[3,3,3,7,7,7])

    def test_invalid_or_duplicate_expressions(self):
        _,_,fixed,_=example()
        for expr in ("open('foo')","np.mean(referenceAge)","np.max(all_impact)"):
            with self.assertRaises(ValueError):
                exp.validate_plan(specification(expr),fixed["expr"])

    def test_uncomputable_measure_is_preserved(self):
        _,arr,fixed,seed=example()
        t=exp.measure(arr,fixed,seed,specification("impact"))
        self.assertIn("v1",t["failures"])
        self.assertFalse(any("v1" in row for row in t["rows"]))

    def test_lock_before_measurement_and_separate_contexts(self):
        with tempfile.TemporaryDirectory() as d, patch.object(exp,"inputs",return_value=example()):
            rec = Record(Path(d)/"test",create=True)
            rec.emit("registered",**exp.register())
            client = Dummy()
            exp.perform(rec,client,None)
            self.assertEqual([label for label,_ in client.calls],[
                "source_plan","archive_plan","source_query","source_report","archive_query","archive_report"])
            first,second = client.calls[:2]
            self.assertEqual(first[1],{k:v for k,v in second[1].items() if k!="earlier_proposal"})
            self.assertNotIn("points",first[1])
            self.assertNotIn("points",second[1])
            a,b = client.calls[2][1],client.calls[4][1]
            self.assertNotEqual(a["measurements"],b["measurements"])
            self.assertNotIn(a["plan"],b.values())
            self.assertNotIn(b["plan"],a.values())
            steps=[r["action"] for r in rec.events]
            self.assertEqual(steps[2:6],["planned","planned","locked","computed"])

    def test_report_must_reference_actual_coordinates(self):
        value = dict(answer="x",limitations=[],findings=[dict(claim="x",interpretation="x",
                                                           cells=["unknown"],columns=["measure"])])
        with self.assertRaises(ValueError):
            exp.validate_report(value,[{"cell":"a"}],{"measure"})

    def test_registration_changes_are_rejected(self):
        cfg = exp.register()
        cfg["max_requests"]+=1
        with self.assertRaises(ValueError):
            exp.assert_registered(cfg)
