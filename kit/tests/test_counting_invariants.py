# SPDX-License-Identifier: Apache-2.0
"""Four rules on how imported verdicts enter the promotion figures, held over random cases. For any reviews
of this record's own and any sequence of imports:

  1. no acceptance rate or bound is above what this record's own reviews give;
  2. no later import raises a rate or its bound;
  3. a rejection adds nothing to the count;
  4. the count is never above this record's own.

It calls the functions `trust` calls, `imported_evidence` and `review_figures`, and covers counting only.
What a chain may hold and how one is refused is in test_import_invariants.py.

Run: python3 -m unittest discover kit/tests
"""

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import evidence  # noqa: E402

SEED = 20261230
CASES = 2000
BEGAN = "2027-01-01T00:00:00"
KEYS = ("accepted", "minor_edit", "rejected")


def an_import(rng, i):
    """An entry as `audit-import` writes it, with random counts on days inside and outside the level."""
    by_day = {
        day: {k: rng.choice((0, 0, 1, 3, 12)) for k in KEYS}
        for day in rng.sample(("2026-12-20", "2027-01-05", "2027-01-10", "2027-02-01"), rng.randint(1, 3))
    }
    verdicts = {k: sum(v[k] for v in by_day.values()) for k in KEYS}
    n = sum(verdicts.values())
    return {
        "id": f"r{i}", "type": "evidence_imported", "ts": "2027-01-20T00:00:00", "seat": "s", "category": "c",
        "by": "Ann", "source": "audit-chain", "entries": n, "verdicts": dict(verdicts, unmapped=0),
        "by_day": by_day, "first_hash": "a" * 64, "head_hash": f"{i:064x}",
        "review_digests": [f"{i:08x}{j:024x}" for j in range(n)],
    }  # fmt: skip


class Counting(unittest.TestCase):
    def figures(self, own, imports):
        """(count, acceptance rate, bound) as the kit computes them, and the verdicts it counted by outcome."""
        _, counted, set_aside = evidence.imported_evidence(imports, imports, "s", "c", BEGAN)
        self.assertEqual(set_aside, [], "a generated import was left out, so nothing would be tested")
        q = evidence.review_figures(own, {"imported_counted": counted}, True)
        return (q["count"], q["rate"], q["bound"]), counted

    def test_an_import_can_only_count_against_the_seat(self):
        lowered = shown = 0
        for case in range(CASES):
            rng = random.Random(f"{SEED}/{case}")
            words = ("approved", "approved", "minor_edit", "rejected")
            own = [{"type": "review", "outcome": rng.choice(words)} for _ in range(rng.randrange(15))]
            (base, _), imports = self.figures(own, []), []
            self.assertEqual(base[0], len(own))
            before, had = base, dict.fromkeys(KEYS, 0)
            for i in range(rng.randint(1, 4)):
                imports.append(an_import(rng, i))
                now, counted = self.figures(own, imports)
                new = {k: counted[k] - had[k] for k in KEYS}
                with self.subTest(case=case, step=i, own=len(own), new=new):
                    for name, at in (("rate", 1), ("bound", 2)):
                        self.assertLessEqual(now[at], base[at] + 1e-9, f"{name} above this record's own")
                        self.assertLessEqual(now[at], before[at] + 1e-9, f"{name} raised by a later import")
                    self.assertLessEqual(
                        now[0] - before[0],
                        new["accepted"] + new["minor_edit"],
                        "a rejection added to the count",
                    )
                    self.assertLessEqual(now[0], base[0], "the count is above this record's own")
                lowered += now[1] < before[1]
                shown += new["accepted"] > 0
                before, had = now, counted
        # The cases reach what the rules are about: rates that fall, and acceptances that could have helped.
        self.assertGreater(lowered, CASES // 4)
        self.assertGreater(shown, CASES // 4)


if __name__ == "__main__":
    unittest.main()
