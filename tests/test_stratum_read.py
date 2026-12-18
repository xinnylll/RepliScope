"""All measured cells exactly once, original inputs only, no feedback."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import stratum_read as reader
from scope.record import Record, load


class StratumRead(unittest.TestCase):
    def test_every_packet_matches_exact_original_rows(self):
        packets=list(reader.packets())
        for arm in reader.ARMS:
            data=load(reader.BASE/"runs/sensitivity/evidence"/arm/"measurements.json")
            questions=[ctx for name,ctx in packets if name.split("/")[0]==arm]
            self.assertEqual([row for q in questions for row in q["rows"]],data["rows"])
            for ctx in questions:
                self.assertEqual(set(ctx),{"rows","formulas","question"})
                self.assertEqual(ctx["question"],load(reader.BASE/reader.REG)["question"])
                self.assertEqual(ctx["formulas"],data["fields"])
                self.assertEqual(len({r["band"] for r in ctx["rows"]}),1)
                self.assertEqual(len({r["team"] for r in ctx["rows"]}),10)

    def test_every_context_read_once_even_if_uninformative(self):
        calls=[]
        class Stub:
            def ask(self,task,data,label,limit):
                calls.append((task,data))
                return {}
        with TemporaryDirectory() as d:
            rec=Record(Path(d)/"evidence",create=True)
            rec.emit("registered",**reader.specification())
            reader.perform(rec,Stub())
            self.assertEqual(calls,[(reader.TASK,q) for _,q in reader.packets()])
            self.assertEqual(list(rec.events[-1]["readings"]),list(rec.events[0]["jobs"]))
