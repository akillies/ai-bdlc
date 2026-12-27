# SPDX-License-Identifier: Apache-2.0
"""Known values for the statistics the kit prints, so a change to the arithmetic is noticed."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from core.evidence import wilson  # noqa: E402
from core.stats import holm, mcnemar_exact, paired_difference, wilson_interval  # noqa: E402


class Stats(unittest.TestCase):
    def test_the_interval_on_a_rate(self):
        low, high = wilson_interval(5, 5)
        self.assertAlmostEqual(low, 0.5655, places=3)
        self.assertEqual(high, 1.0)
        low, high = wilson_interval(4, 5)
        self.assertAlmostEqual(low, 0.3755, places=3)
        self.assertAlmostEqual(high, 0.9638, places=3)
        self.assertAlmostEqual(
            wilson_interval(29, 30)[0], wilson(29, 30), places=9
        )  # one formula, two callers
        self.assertEqual(wilson_interval(0, 0), (0.0, 1.0))

    def test_the_exact_paired_test(self):
        # Five wins to none is the least that reaches one in twenty; four to none does not.
        self.assertEqual(mcnemar_exact(5, 0), 1 / 32)
        self.assertEqual(mcnemar_exact(4, 0), 1 / 16)
        self.assertEqual(mcnemar_exact(7, 1), 9 / 256)
        self.assertEqual(mcnemar_exact(0, 0), 1.0)
        self.assertEqual(mcnemar_exact(0, 5), 1.0)

    def test_the_correction_for_several_comparisons(self):
        self.assertEqual(holm({"a": 0.01, "b": 0.04, "c": 0.03}), {"a": 0.03, "c": 0.06, "b": 0.06})
        self.assertEqual(holm({}), {})

    def test_the_interval_on_a_paired_difference(self):
        same = [True] * 20
        diff, low, high = paired_difference(same, same)
        self.assertEqual(diff, 0.0)
        self.assertLess(low, 0)
        self.assertGreater(high, 0)
        worse = [False] * 8 + [True] * 16
        diff, low, high = paired_difference(worse, [True] * 24)
        self.assertAlmostEqual(diff, -1 / 3)
        self.assertLess(high, 0)  # a fall of eight in twenty four is not chance
        self.assertLess(low, -0.10)
        self.assertGreaterEqual(low, -1.0)


if __name__ == "__main__":
    unittest.main()
