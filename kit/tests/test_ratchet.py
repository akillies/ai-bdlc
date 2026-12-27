"""Repeated corrections become proposals for a checked mechanism, `trust` says when each evaluation last
ran, and a time-based wait states its reason.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, OWNER, SEAT, Base  # noqa: E402

ROUNDING = "Round time entries to quarter hours before the reminder is drafted"
SHOW = os.environ.get("RATCHET_SHOW")


def show(title, text):
    if SHOW:
        print(f"\n--- {title}\n{text}")


class Ratchet(Base):
    def setUp(self):
        super().setUp()
        self.init()

    def correct(self, reason=ROUNDING):
        return self.log("review", "--outcome", "rewritten", "--reason", reason)

    def brief(self):
        return self.run_tool("brief", self.d, "--person", OWNER, ok=0).stdout

    def trust(self, *more):
        return self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, *more, ok=0).stdout

    def accepted(self):
        self.correct()
        first = self.run_tool("lessons", self.d, "list", ok=0).stdout.split()[0]
        self.run_tool("lessons", self.d, "accept", "--id", first, "--by", OWNER, ok=0)
        return first

    def test_each_failure_of_accepted_guidance_is_counted_and_the_commands_are_offered(self):
        first = self.accepted()
        self.correct()
        once = self.brief()
        self.assertIn(f"failed 1 time for {first}", once)
        self.assertIn(f"case --from {first} --kind must_never_fail --by NAME", once)
        self.assertIn(f"may_never in seats/{SEAT}.json", once)
        self.assertIn(f"harness --seat {SEAT}", once)
        self.correct("Round the time entries to quarter hours before drafting the reminder")
        twice = self.brief()
        show("brief after two repeats", twice)
        self.assertIn(f"failed 2 times for {first}", twice)

    def test_week_draft_and_the_monthly_check_say_it_too(self):
        first = self.accepted()
        self.correct()
        out = self.run_tool(
            "week", self.d, "draft", "--briefcase", "seat:" + SEAT, "--by", OWNER, ok=0
        ).stdout
        show("week draft", out)
        self.assertIn(f"failed 1 time for {first}", out)
        retro = os.path.join(self.d, "rhythm", "seat-" + SEAT)
        with open(os.path.join(retro, "2027-W01", "retro.json")) as f:
            text = f.read()
        self.assertIn("has now failed 1 time for it", text)
        month = self.run_tool("week", self.d, "month", "--by", OWNER, ok=0).stdout
        self.assertIn("case --from", month)

    def test_a_guidance_that_held_prints_no_proposal(self):
        self.accepted()
        self.assertNotIn("Turn it into something", self.brief())

    def test_trust_dates_the_evaluation_and_flags_one_never_run(self):
        self.build_set()
        before = self.trust()
        show("trust before any run", before)
        self.assertIn("never run for this seat. Run `eval`", before)
        self.assertEqual(self.evaluate().returncode, 0)
        after = self.trust()
        self.assertIn("last run 2027-01-04 on the set as it stands", after)
        self.assertRegex(after, r"evaluation set passed: version .*run 2027-01-04")
        self.assertNotIn("Run `eval` again", after)

    def test_a_set_or_role_change_after_the_run_is_flagged(self):
        self.build_set()
        self.evaluate()
        self.tick()
        self.edit(f"evaluations/{CAT}.json", lambda s: s.update(pass_mark=s["pass_mark"]))
        self.edit(f"evaluations/{CAT}.json", lambda s: s["cases"][0].update(case="Changed wording"))
        out = self.trust()
        show("trust after the set changed", out)
        self.assertIn("on an earlier form of the set", out)

    def test_an_unmet_time_wait_states_its_reason_and_the_rehearse_pointer_needs_time_alone(self):
        self.build_set()
        out = self.trust()
        show("trust at day zero", out)
        self.assertIn("minimum time at level:", out)
        self.assertIn("rare mistakes do not show in a short run", out)
        self.assertNotIn("Only time is left", out)
        from core.freshness import annotate

        checks = [{"check": "minimum time at level", "ok": False, "detail": ""}]
        self.assertTrue(annotate(self.d, [], checks, SEAT, CAT))
        self.assertIn("watched", checks[0]["reason"])
        checks.append({"check": "acceptance rate", "ok": False, "detail": ""})
        self.assertFalse(annotate(self.d, [], checks, SEAT, CAT))

    def test_the_decider_can_state_a_reason_when_a_time_figure_is_raised(self):
        why = "Month end close is slow here, so a seat is watched through one close."
        self.run_tool(
            "set", self.d, "min_days_at_level_0", "--value", "21", "--by", OWNER, "--reason", why, ok=0
        )
        with open(os.path.join(self.d, "policy.json")) as f:
            policy = json.load(f)
        self.assertEqual(policy["min_days_at_level"]["0"], 21)
        self.assertEqual(policy["reasons"]["min_days_at_level"], why)
        self.build_set()
        self.assertIn(why, self.trust())
        self.assertNotEqual(
            self.run_tool("set", self.d, "min_days_at_level_0", "--value", "7", "--by", OWNER).returncode, 0
        )
        self.assertNotEqual(
            self.run_tool("set", self.d, "cooldown_days_one_level", "--value", "3", "--by", OWNER).returncode,
            0,
        )

    def test_a_cooldown_states_the_reason_of_the_demotion_that_set_it(self):
        from core.freshness import wait_reason

        for trigger, words in (("privacy_breach", "cause can be found"), ("reversal_rate", "seen to hold")):
            rec = [{"type": "demotion", "seat": SEAT, "categories": [CAT], "trigger": trigger}]
            self.assertIn(words, wait_reason(self.d, rec, "no cooldown in force", SEAT, CAT))
