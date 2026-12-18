"""The balance supplement counts actual articles at the original grouping grain."""
import unittest
from pathlib import Path
import numpy as np

from study.balance import counts
from study.supplement_checks import balance


class Balance(unittest.TestCase):
    def test_exact_zero_and_strict_signs(self):
        row = counts(np.array([-0.1, -0., 0., np.nextafter(0.,1.), 2.0]))
        self.assertEqual((row["positive"],row["zero"],row["negative"]),(2,2,1))
        self.assertEqual(float(row["pct_zero"]),40.0)

    def test_reject_invalid_denominators(self):
        for data in ([],[1,np.nan],[np.inf,-1]):
            with self.assertRaises(ValueError):
                counts(np.asarray(data))

    def test_team_totals_match_prior_frozen_populations(self):
        rows=balance(Path(__file__).resolve().parents[1])
        self.assertEqual(len(rows),10)
        self.assertEqual(sum(r["articles"] for r in rows),23_573_988)
        for r in rows:
            self.assertAlmostEqual(sum(r[k] for k in ("pct_positive","pct_negative","pct_zero")),100,7)
