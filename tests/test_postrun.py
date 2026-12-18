"""Independent guardrails for the published study, outside the agent's import path."""
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations
from pathlib import Path
import json
import math
import re
import tempfile
import unittest
from unittest.mock import patch

from pypdf import PdfReader, PdfWriter

from investigation.engine import verify
from investigation.offline import Recorded, details
from investigation.recovery import original, revision, verify_revision
from replay import ReplayRecord
from scope.record import Record, load, digest
from study.audit import lower_tail, tails
from study.check import BASE, fig2, fig3, validate_review
from study.printing import bind
from study.reviewed import assemble


class Sampling(unittest.TestCase):
    def test_exact_counts_against_enumeration(self):
        for N in range(2,9):
            for total in range(N+1):
                for size in range(1,N+1):
                    observed = [sum(v<total for v in draw) for draw in combinations(range(N),size)]
                    for cut in range(-1,size+2):
                        answer=sum(x<=cut for x in observed)/len(observed)
                        self.assertAlmostEqual(lower_tail(N,total,size,cut),answer,places=13)

    def test_bounds_cover_ties(self):
        population=[-1,-1,0,0,0,1,2,2]
        scores=[]
        for draw in combinations(population,4):
            lower=sum(x<0 for x in draw)
            tied=sum(x==0 for x in draw)
            scores.append((lower+((tied+1)/2 if tied else 0))*25)
        for v in range(101):
            b=tails(8,4,2,3,v)
            self.assertGreaterEqual(b["lower_tail_bound"]+1e-14,sum(s<=v for s in scores)/len(scores))
            self.assertGreaterEqual(b["upper_tail_bound"]+1e-14,sum(s>=v for s in scores)/len(scores))

    def test_conditional_scope_and_counts(self):
        f=load(BASE/"deliverables/study/numerical_audit.json")
        self.assertEqual(len(f["rows"]),60)
        for row in f["rows"]:
            observed=tails(f["population"], f["sample_size"], row["below"], row["equal"], row["source"])
            for k,v in observed.items():
                self.assertTrue(math.isclose(v,row[k],rel_tol=1e-12))


class Publication(unittest.TestCase):
    def test_original_prefix_and_actual_last_response(self):
        old=Record(BASE/"runs/fig3a-initial/evidence")
        rec=Record(BASE/"runs/fig3a/evidence")
        verify_revision(rec)
        self.assertEqual(old.events,rec.events[:len(old.events)])
        self.assertEqual(load(BASE/"protocols/fig3a.json")["distribution"],original())
        self.assertEqual(json.loads(load(old.root/old.events[-2]["path"])["text"]),
                         load(rec.root/"assessment.json"))
        self.assertEqual(revision(old.events),load(BASE/"protocols/fig3a-revision.json"))
        with self.assertRaises(ValueError):
            revision(rec.events)

    def test_original_messages_unchanged_by_validator_revision(self):
        old=(BASE/"history/fig3a-registration-01/design.py.txt").read_bytes()
        current=(BASE/"investigation/design.py").read_bytes()
        self.assertEqual(old.split(b"def materials")[0],current.split(b"def materials")[0])

    def test_replay_rejects_changed_context_before_answer(self):
        archive=Record(BASE/"runs/fig3a/evidence")
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
            rec=ReplayRecord(archive,Path(tmp)/"events")
            for event in archive.events[:2]:
                rec.emit(event["action"], **details(event))
            first=archive.events[2]
            with patch("investigation.offline.load",side_effect=AssertionError("Read an answer")), \
                 self.assertRaisesRegex(ValueError,"Replay mismatch"):
                Recorded(rec).ask(first["task"],{"task":"changed","materials":{}},
                                  first["label"],first["max_tokens"])

    def test_record_suffices_for_both_publications(self):
        with patch("socket.socket.connect",side_effect=AssertionError("network")), redirect_stdout(StringIO()):
            facts=fig2(BASE)
            rec=verify(BASE/"runs/fig3a/evidence")
            result=fig3(BASE)
            validate_review(BASE,result)
            _,_,review,_=assemble()
        self.assertEqual(review,load(BASE/"deliverables/study/fig3a/checked.json"))
        self.assertEqual(rec.head,review["head"])
        self.assertEqual(facts["population"],load(rec.root/"estimates.json")["population"])

    def test_study_contains_verified_sections(self):
        root = BASE/"deliverables/study"
        doc=PdfReader(root/"RepliScope-Report.pdf")
        self.assertEqual(len(doc.pages),14)
        source1=PdfReader(BASE/"runs/release/report/RepliScope-Fig2a.pdf")
        source2=PdfReader(root/"fig2a/Sensitivity.pdf")
        source3=PdfReader(root/"fig3a/RepliScope-Fig3a.pdf")
        sections = [p for pdf in (source1,source2,source3) for p in pdf.pages]
        for number, (original, combined) in enumerate(zip(sections, doc.pages[1:11], strict=True), 2):
            # Every character apart from the standalone counter must survive assembly.
            expected, count = re.subn(r"(?m)^\d{2}    /    \d{2}$", f"{number}    /    14",
                                      original.extract_text())
            self.assertEqual(count, 1)
            self.assertEqual(combined.extract_text(), expected)
        records=load(root/"fig3a/checked.json")
        text=doc.pages[10].extract_text()
        self.assertIn(str(records["within_two"])+" of "+str(records["n"]),text)
        self.assertIn(str(records["covered"])+" published",text)
        self.assertTrue(all("\ufffd" not in page.extract_text() for page in doc.pages))

    def test_combined_page_numbers_and_bookmarks(self):
        doc = PdfReader(BASE/"deliverables/study/RepliScope-Report.pdf")
        self.assertEqual([doc.get_destination_page_number(d)+1 for d in doc.outline], [1, 2, 6, 7, 12, 13, 14])
        for number, page in enumerate(doc.pages, 1):
            counters = re.findall(r"(?m)^(\d+) +/ +(\d+)$", page.extract_text())
            self.assertEqual(counters, [(str(number), "14")])

    def test_missing_counter_blocks_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"unexpected.pdf"
            target = Path(tmp)/"combined.pdf"
            pdf = PdfWriter()
            pdf.add_blank_page(width=595, height=842)
            pdf.write(source)
            with self.assertRaisesRegex(ValueError, "Expected one footer counter"):
                bind(target, "Test", [("Blank", source)], continuous=True)
            self.assertFalse(target.exists())


if __name__=="__main__":
    unittest.main()
