"""Negative controls for the offline path. No private requests, data cache or API keys."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from replay_checks import cases, check_program, decision
from replay import BASE, RUNS, ReplayRecord, recorded_agent, run_again
from scope.discovery import DECIDE
from scope.materials import CATALOG, task
from scope.record import Record


class TestReplay(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.source = BASE / RUNS["release"]
        self.original = Record(self.source)

    def first_request(self):
        # Use the real pre-request event prefix. No data extraction or estimates are faked.
        pos = next(i for i, e in enumerate(self.original.events) if e["action"] == "send")
        rec = ReplayRecord(self.original, self.tmp/"scratch")
        rec.start()
        rec.events.extend(self.original.events[1:pos])
        agent = recorded_agent(rec, self.original.events[pos]["model"])
        return agent, {"task": task(), "catalog": CATALOG, "opened": {}}

    def test_replay_has_no_network_dependency(self):
        agent, fields = self.first_request()
        with patch("urllib.request.urlopen", side_effect=AssertionError("Network attempted")), \
                patch("socket.socket.connect", side_effect=AssertionError("Network attempted")), \
                redirect_stdout(StringIO()):
            reply = agent.ask(DECIDE, fields, "select", 520)
        self.assertEqual(reply["action"], "read")
        self.assertEqual(agent.index, 1)
        self.assertEqual(agent.rec.events, self.original.events[:len(agent.rec.events)])

    def test_changed_instruction_stops_before_receipt_read(self):
        agent, fields = self.first_request()
        with patch("replay.load", side_effect=AssertionError("Read archived response")), \
                patch("replay.filehash", side_effect=AssertionError("Opened archived response")):
            with self.assertRaisesRegex(ValueError, "differs. No answer read"):
                agent.ask(DECIDE + " ", fields, "select", 520)
        self.assertEqual(agent.index, 0)

    def test_request_metadata_must_match(self):
        agent, fields = self.first_request()
        with self.assertRaisesRegex(ValueError, "Replay mismatch at send"):
            agent.ask(DECIDE, fields, "unexpected_stage", 520)

    def test_receipt_bytes_must_match(self):
        agent, fields = self.first_request()
        self.original.root = self.tmp/"changed"
        replies = self.original.root/"responses"
        replies.mkdir(parents=True)
        (replies/"01.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Receipt changed for 01"):
            agent.ask(DECIDE, fields, "select", 520)

    def test_interrupted_or_changed_runs_fail(self):
        rec = ReplayRecord(self.original, self.tmp/"workspace")
        rec.start()
        with self.assertRaisesRegex(ValueError, "requires intake"):
            rec.next_event("computed")
        selected = self.tmp/"copy"
        shutil.copytree(self.source, selected, ignore=shutil.ignore_patterns("private"))
        (selected/"comparison.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Changed registered object"):
            check_program(selected)

    def test_existing_output_is_never_overwritten(self):
        with self.assertRaises(FileExistsError):
            run_again("release", self.tmp/"no-inputs", self.tmp)

    def test_scoring_distinguishes_extra_and_unlocated_flags(self):
        key = {"different": True, "anchor": ["A", "B"]}
        hit = {"status": "conflict", "evidence": ["A", "B"]}
        miss = {"status": "conflict", "evidence": ["A"]}
        result = decision({"findings": [hit, miss]}, key)
        self.assertTrue(result["located"])
        self.assertFalse(result["exact"])
        self.assertFalse(decision({"findings": [miss]}, key)["exact"])
        self.assertFalse(decision({"findings": []}, dict(key, different=False))["exact"])
        self.assertFalse(decision({"findings": [dict(hit, evidence="AB")]}, key)["located"])

    def test_independent_grading_matches_both_closed_batches(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Network attempted")):
            original, repeat = cases(BASE), cases(BASE, 1)
        self.assertEqual(original["overlap"], {"both": 14, "rules_only": 4, "agent_only": 2, "neither": 0})
        self.assertEqual(repeat["overlap"], {"both": 15, "rules_only": 3, "agent_only": 2, "neither": 0})
        self.assertEqual([sum(r["count_disagreement"] for r in b["cases"])
                          for b in (original, repeat)], [6, 5])
        self.assertEqual(len(original["changes"]["gained"]), 14)
        self.assertEqual(original["changes"]["lost"], [])
        self.assertEqual(original["changes"]["new_location"], ["2c021d1f43cb7bf7"])
        self.assertEqual(original["changes"]["lost_location"], ["186defdbf4fb5426"])

    def test_published_case_chart_is_derived_from_the_main_batch(self):
        from design.paired import FILE, render
        from xml.etree import ElementTree
        svg = render()
        self.assertEqual((BASE/FILE).read_bytes(), svg.encode("utf-8"))
        self.assertEqual(len(ElementTree.fromstring(svg).findall(".//{*}rect[@rx]")), 62)
