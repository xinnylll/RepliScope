"""Offline checks on receipts and independent numerical methods, including deliberately bad data."""
from contextlib import redirect_stdout
import io
from pathlib import Path
from unittest.mock import patch
import unittest

import numpy as np
from pypdf import PdfReader

from replay_checks import table
from scope.record import load
from study import check_claims, strata, supplement_checks as snap, trends

BASE=Path(__file__).resolve().parents[1]


class Distribution(unittest.TestCase):
    def test_ranks_enumerated_with_ties(self):
        x=np.array([2,0,-4,4,0,0,1,2],dtype=float)
        ordered,values=strata.rank_all(x)
        def rank(z):
            positions=[j for j,t in enumerate(sorted(x),1) if t==z]
            return 100/len(x)*(sum(positions)/len(positions) if positions else sum(x<z))
        np.testing.assert_allclose(values,[rank(z) for z in x])
        for z in range(-5,6):
            self.assertAlmostEqual(rank(z),strata.locate(ordered,z))
        with self.assertRaises(ValueError):
            strata.rank_all(np.array([0,np.nan]))

    def test_missing_sign_is_never_imputed(self):
        x=np.array([2.,4.])
        result=strata.classify(x,strata.rank_all(x)[1])
        self.assertIsNone(result["rank_zero"])
        self.assertIsNone(result["rank_negative"])
        self.assertEqual(result["rank_positive"],75)
        self.assertEqual(result["positive"],2)

    def test_order_and_different_descriptions(self):
        values=[(4,1),(2,3),(3,3),(1,2)]
        rows=[dict(team=x,m=y,n=x*100) for x,y in values]
        result=trends.summarize(rows,"m")
        self.assertEqual((result["up"],result["down"],result["flat"]),(1,1,1))
        self.assertEqual(result["last_minus_first"],-1)
        self.assertAlmostEqual(result["slope"],-0.3)
        with self.assertRaises(ValueError):
            trends.summarize(rows+rows[:1],"m")

    def test_margins_and_class_weighted_means(self):
        groups=snap.balance(BASE)
        check=snap.strata(BASE,groups)
        self.assertEqual({r["cell"] for r in check},
                         {r["cell"] for r in table(BASE/"runs/fig3a/evidence/point_errors.csv")})
        rows=table(BASE/"deliverables/study/strata.csv")
        rows[0]["positive"]=str(int(rows[0]["positive"])+1)
        with patch.object(snap,"table",return_value=rows),self.assertRaises(ValueError):
            snap.strata(BASE,groups)

    def test_all_published_trends(self):
        self.assertEqual(len(trends.verify(BASE)),72)
        for row in trends.verify(BASE):
            self.assertEqual(row["up"]+row["flat"]+row["down"],9)


class Receipts(unittest.TestCase):
    def test_archive_verifies_without_network(self):
        with redirect_stdout(io.StringIO()),patch("socket.socket.connect",side_effect=AssertionError):
            summary=snap.complete(BASE)
        self.assertEqual(len(summary["heads"]),3)
        self.assertEqual(len(summary["audit"]["trail"]),12)
        self.assertEqual(len(summary["readings"]["answers"]),12)
        event=load(BASE/"deliverables/study/publication.json")
        self.assertEqual(event["parents"][-3:],summary["heads"])

    def test_reviewer_explanation_cannot_be_added_to_claim(self):
        original=list(check_claims.cases(BASE))
        original[0][1]["other_comment"]="unsolicited interpretation"
        with patch.object(check_claims,"cases",return_value=original), self.assertRaises(ValueError):
            check_claims.recorded(BASE)

    def test_edited_stratum_no_longer_matches(self):
        def edit(path):
            obj=load(path)
            if Path(path).name=="reading.json":
                obj["conclusion"]="manually changed"
            return obj
        with patch.object(snap,"load",side_effect=edit), self.assertRaises(ValueError):
            snap.readings(BASE)

    def test_ledger_summaries_match_offline_tool_replay(self):
        from claim_audit import replay as review
        from stratum_read import replay as read
        for name,fn in [("claim-audit",review),("stratum-read",read)]:
            cfg=load(BASE/"protocols"/(name+".json"))
            with redirect_stdout(io.StringIO()),patch("socket.socket.connect",side_effect=AssertionError):
                result=fn(BASE/("runs/"+name+"/evidence"),cfg)
            self.assertIn(result,load(BASE/"deliverables/study/publication.json")["parents"])

    def test_page_content_comes_from_records(self):
        pages=PdfReader(BASE/"deliverables/study/RepliScope-Report.pdf").pages
        fits=pages[11].extract_text()
        for row in trends.verify(BASE):
            if row["arm"]=="archive" and row["field"] in ("v2","v3"):
                for field,places in [("slope",3),("last_minus_first",2)]:
                    self.assertIn(f"{row[field]:+.{places}f}",fits)
        distribution=pages[13].extract_text()
        for r in snap.balance(BASE):
            for key in ("pct_positive","pct_zero","pct_negative"):
                self.assertIn(f"{r[key]:.2f}",distribution)
