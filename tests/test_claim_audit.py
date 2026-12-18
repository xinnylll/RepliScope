"""The fact checker must receive only a single assertion and its own query results."""
import sqlite3
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from scope.record import Record, load
import claim_audit as audit


class ClaimAudit(unittest.TestCase):
    def test_all_and_only_exact_assertions(self):
        items=audit.queue()
        expected=[]
        for arm in audit.ARMS:
            findings=load(audit.INPUT/arm/"report.json")["findings"]
            expected.extend((f"{arm}/{i:02}",f["claim"]) for i,f in enumerate(findings,1))
        self.assertEqual([(n,c["claim"]) for n,c,_ in items],expected)
        for _,context,rows in items:
            self.assertEqual(set(context),{"claim","schema"})
            self.assertEqual(set(context["schema"]),{"columns","labels","measurements","table"})
            self.assertEqual(list(rows[0]),context["schema"]["columns"])
            self.assertEqual(len(rows),60)

    def test_only_local_read_queries(self):
        rows=[{"cost":1},{"cost":2}]
        for query in ("DELETE FROM points","SELECT * FROM other","SELECT * FROM sqlite_schema"):
            with self.assertRaises((ValueError,sqlite3.Error)):
                audit.run_queries(dict(method="fixture",queries=[query]),rows)
        sql="SELECT sum(cost) AS total FROM points"
        self.assertEqual(audit.run_queries(dict(method="test",queries=[sql]),rows)[0]["rows"],[dict(total=3)])
        with self.assertRaises(ValueError):
            audit.run_queries(dict(method="fixture",queries=[sql]*3),rows)

    def test_isolated_context_and_no_verdict_retry(self):
        calls=[]
        class Stub:
            def ask(self,task,data,label,limit):
                calls.append((task,data))
                if task==audit.DESIGN:
                    return dict(method="test",queries=["SELECT cost FROM points"])
                return dict(verdict="unresolved",evidence="",statement="",limits="fixture")
        cfg=audit.config()
        cases=[(f"job/{i}",dict(claim=str(i),schema={}),[{"cost":i}]) for i in range(2)]
        with TemporaryDirectory() as tmp,patch.object(audit,"queue",return_value=cases):
            rec=Record(Path(tmp)/"ledger",create=True)
            rec.emit("registered",**cfg)
            audit.perform(rec,Stub())
        self.assertEqual(len(calls),4)
        for i,(_,context,rows) in enumerate(cases):
            self.assertEqual(calls[2*i],(audit.DESIGN,context))
            self.assertEqual(calls[2*i+1],(audit.JUDGE,dict(context,tests=[
                dict(sql="SELECT cost FROM points",rows=rows,truncated=False)])))

    def test_no_silent_success_after_invalid_response(self):
        class Stub:
            def ask(self,*args):
                return {}
        with TemporaryDirectory() as tmp:
            rec=Record(Path(tmp)/"ledger",create=True)
            self.assertIsNone(audit.attempt(rec,Stub(),"job/1","judge",{},audit.validate_verdict))
            self.assertEqual([e["action"] for e in rec.events],["model_output","format_error"]*2)
