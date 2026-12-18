"""Tests use invented measurements and a fake transport only, never public panel results."""
import contextlib
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch, Mock

import numpy as np

from investigation import engine, design, scoring
from investigation.tools import Bench, mask, scalar, select, sampling
from investigation.offline import replay
from scope.record import Record, filehash, load, digest


def fixture():
    data = np.array([[2,3,0,8,4], [1,8,0,2,7], [2,1,0,9,3], [1,7,0,3,6],
                     [1,2,0,7,4], [2,4,0,3,6], [7,1,0,5,6]], dtype=float)
    plan = dict(group="teamsize", start=1, stop=2, filter="True",
                bands=[dict(label="0-40", where="referenceAge < 5", basis=["C01L01"]),
                       dict(label="40-100", where="referenceAge >= 5", basis=["C01L01"])],
                expr="np.mean(impact)", basis=["C01L01"], assumptions=[])
    docs = dict(article={"P01":"Demonstration"},notebook={"1":{"C01L01":"Demonstration"}},
                records={"fields_in_order":["teamsize","impact","disruption","referenceAge","referencePopularity"]})
    book = [(None, "40-100%", "0-40%", "Team size"), (None,1,5,2), (None,2,8,1)]
    return data, plan, docs, book


class Measurements(unittest.TestCase):
    def setUp(self):
        self.a, self.spec, self.docs, self.book = fixture()
        self.m = design.assignments(self.a, self.spec)
        self.values = design.calculate(self.a, self.spec, self.m, 41)
        self.points = scoring.join(self.values["rows"], scoring.targets(self.book))
        self.bench = Bench(self.a, 41, self.spec["expr"], self.points,
                           lambda:design.groups(self.a, self.spec, self.m))

    def test_keyed_grid_and_sign(self):
        self.assertEqual(self.values["included"], 6)
        self.assertEqual([r["n"] for r in self.points], [2,1,1,2])
        self.assertEqual([r["estimate"] for r in self.points], [7.5,2,4,2])
        self.assertEqual([r["source"] for r in self.points], [8,2,5,1])
        self.assertEqual([r["error"] for r in self.points], [-.5,0,-1,1])
        summary = scoring.describe(self.points)
        self.assertEqual(summary["mae"], .625)
        self.assertEqual(summary["bands"][0]["estimate_slope"], -3.5)
        self.assertEqual(summary["bands"][1]["source_gap"], 1)

    def test_reject_missing_keys_or_duplicate_worksheet(self):
        with self.assertRaises(ValueError):
            scoring.join(self.values["rows"][:-1], scoring.targets(self.book))
        with self.assertRaises(ValueError):
            scoring.targets(self.book + self.book[1:])

    def test_bad_partition_or_ineligible_predicate(self):
        for condition in ("referenceAge > 8", "True"):
            self.spec["bands"][1]["where"] = condition
            with self.assertRaises(ValueError):
                design.assignments(self.a,self.spec)
        for bad in ("np.mean(impact)", "all_impact>1","teamsize"):
            with self.assertRaises(ValueError):
                mask(self.a,bad)
        with self.assertRaises(ValueError):
            scalar("np.mean(all_impact)+np.mean(impact)")

    def test_query_measure_profile_reuse(self):
        before = digest(self.points)
        result = self.bench.execute("t1", dict(tool="measure", args={"expr":"np.max(impact)", "where":"True"}))
        self.assertEqual([r["value"] for r in result["rows"]], [8,2,4,3])
        q = "SELECT avg(t1.value-points.estimate) AS gap FROM points JOIN t1 USING(cell)"
        out = self.bench.execute("t2", dict(tool="query",args={"sql":q}))
        self.assertEqual(out["rows"], [{"gap":.375}])
        p = self.bench.execute("t3",dict(tool="profile",args={"field":"impact","where":"teamsize == 2"}))
        self.assertEqual(p["rows"][0]["n"], 3)
        self.assertEqual(p["rows"][0]["p50"], 3)
        self.assertEqual(digest(self.points), before)
        self.assertNotIn("repeat",self.bench.menu())

    def test_sampling_reproducible(self):
        pts = [dict(stat=1, source=4, cell="A")]
        spec = "percentileofscore(sample(all_impact, 4), np.mean(impact))"
        self.assertEqual(sampling(self.a, spec, 12, pts, 20), sampling(self.a, spec, 12, pts, 20))
        self.assertIn("repeat",Bench(self.a,2,spec,pts,None).menu())

    def test_read_only_bounds(self):
        for q in ["UPDATE points SET team=0", "SELECT * FROM sqlite_master",
                  "SELECT load_extension('x') AS f", "PRAGMA database_list", "ATTACH 'x' AS y",
                  "SELECT * FROM points; SELECT * FROM points", "SELECT random() AS r",
                  "SELECT 1 AS c, 3 AS c", "SELECT * FROM pragma_table_info('points')"]:
            with self.subTest(q=q),self.assertRaises((sqlite3.Error,ValueError)):
                select(self.bench.tables, q)
        rows, truncated = select(self.bench.tables, "SELECT a.team FROM points a,points b,points c,points d")
        self.assertTrue(truncated)
        self.assertEqual(len(rows), 100)

    def test_refuse_early_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec = Record(Path(tmp)/"r", create=True)
            with contextlib.redirect_stdout(io.StringIO()):
                rec.emit("registered")
            with patch.object(scoring,"load_workbook") as opened, self.assertRaises(ValueError):
                scoring.score(rec, Path(tmp), {}, {})
            opened.assert_not_called()


class SyntheticFlow(unittest.TestCase):
    def test_closure_and_replay(self):
        a, spec, docs, book = fixture()
        audit = {"findings":[dict(status="agrees",subject="toy",paper="toy",code="toy",
                                  evidence=["C01L01","P01"])], "recipe":"toy", "limits":[]}
        stop = dict(observation="toy",purpose="done",tool="stop",args={})
        q = dict(observation="toy",purpose="arithmetic",tool="query",args={"sql":"SELECT sum(n) AS count_n FROM points"})
        text = dict(answer="toy",findings=[dict(claim="toy",support=["G001"],scope="toy")],unresolved=[])
        responses = iter([{},dict(cells=[1],purpose="read"), audit, spec, q, stop, text, stop, text, text])
        sent = []
        def mock_request(request, timeout):
            sent.append(json.loads(request.data))
            response = dict(id="fake-"+str(len(sent)), model="offline-test", usage={},
                            choices=[dict(message=dict(content=json.dumps(next(responses))),finish_reason="stop")])
            return io.BytesIO(json.dumps(response).encode())
        wb = Mock()
        wb.__getitem__ = Mock(return_value=Mock(values=book))
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()), \
             patch.dict(os.environ, {"DASHSCOPE_API_KEY":"test-key-only"}, clear=True), \
             patch.object(design,"materials",return_value=(docs,a)), \
             patch.object(scoring,"load_workbook",return_value=wb):
            path = Path(tmp)
            (path/"s5.xlsx").write_bytes(b"test-only")
            with patch.object(scoring,"SHA",filehash(path/"s5.xlsx")), patch.object(engine,"SHA",filehash(path/"s5.xlsx")):
                root = path/"data"
                cfg = engine.protocol("3a", "offline-test")
                with patch("urllib.request.urlopen",side_effect=mock_request):
                    rec = engine.live(root,path,path,cfg)
                self.assertEqual(len(sent),10)
                self.assertEqual(len([e for e in rec.events if e["action"]=="validation_error"]),1)
                self.assertFalse(any('"points":' in m["messages"][1]["content"] for m in sent[:4]))
                self.assertNotIn("count_n", sent[7]["messages"][1]["content"])
                self.assertIn("count_n",sent[9]["messages"][1]["content"])
                with patch("urllib.request.urlopen",side_effect=AssertionError("live client used")):
                    self.assertEqual(replay(root,path,path),rec.head)
                with self.assertRaises(FileExistsError):
                    engine.live(root,path,path,cfg)
                (root/"estimates.csv").write_text("edited")
                with self.assertRaises(ValueError):
                    engine.verify(root)
