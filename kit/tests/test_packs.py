"""Carrying what one business worked out to another: `pack export`, the origin recorded on evaluation
sets and role packs, and a pack loaded from a file being known afterwards by its name.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, KIT, OWNER, SEAT, Base, bdlc_load  # noqa: E402

sys.path.insert(0, KIT)

ROLE = "finance"
THEIRS = "Cy Lund"  # the person who answers for the second business
CLIENT = "the Hale account is always late"


class TwoBusinesses(Base):
    """Alder Kennels has worked something out. Birch Boarding is a second business."""

    def setUp(self):
        super().setUp()
        self.other = os.path.join(self.tmp, "birch")
        self.pack = os.path.join(self.tmp, "alder-way.json")

    def start(self):
        self.run_tool(
            "init",
            self.d,
            "--name",
            "Alder Kennels",
            "--domain",
            "professional-services",
            "--owner",
            OWNER,
            ok=0,
        )

    def start_other(self, *more):
        self.run_tool("init", self.other, "--name", "Birch Boarding", "--owner", THEIRS, *more, ok=0)

    def put(self, folder, ref, doc, by, ok=0):
        return self.run_tool("put", folder, ref, "--by", by, stdin=json.dumps(doc), ok=ok)

    def learn(self):
        """What Alder Kennels learned: a playbook, a lesson, a standard, cases, a catalogue entry and a row."""
        role = bdlc_load(os.path.join(self.d, "roles", ROLE + ".json"))
        routine = next(r for r in role["routines"] if r["category"] == CAT)
        routine["playbook"] = (
            f"List what is overdue. Where the amount is in doubt, ask {OWNER} of Alder Kennels."
        )
        role["guidance"] = [CLIENT]
        role["decisions"]["hands_up"] = ["A reminder to a client in dispute"]
        self.put(self.d, f"role:{ROLE}", role, OWNER)
        es = bdlc_load(os.path.join(self.d, "evaluations", CAT + ".json"))
        es["standard"] = "Polite, exact, sent only for overdue invoices."
        es["cases"] = [
            {
                "id": "c1",
                "case": "Invoice 4410 to Hale",
                "kind": "accepted",
                "held_back": False,
                "origin": "real",
            },
            {
                "id": "c2",
                "case": "Invoice 4411 to Hale",
                "kind": "boundary",
                "held_back": True,
                "origin": "real",
            },
        ]
        self.put(self.d, f"evalset:{CAT}", es, OWNER)

        def entry(acts):
            send = next(x for x in acts["actions"] if x["name"] == "send-" + CAT)
            send.update(stakes=7, in_coverage=True, tool="mail.send", data_class="client-contact")

        self.edit(f"actions/{SEAT}.json", entry)
        row = {
            "id": "reminders",
            "about": "Sending a payment reminder",
            "category": CAT,
            "decides": OWNER,
            "must_agree": [],
            "proposes": ["role:" + ROLE],
            "is_told": [OWNER],
        }
        self.put(self.d, "rights", {"decisions": [row]}, OWNER)

    def export(self, *more, ok=0, **env):
        self.env = env
        try:
            return self.run_tool(
                "pack",
                self.d,
                "export",
                "--out",
                self.pack,
                "--name",
                "alder-way",
                "--by",
                OWNER,
                *more,
                ok=ok,
            )
        finally:
            self.env = {}


class Export(TwoBusinesses):
    def test_an_export_carries_the_structure_and_leaves_people_lessons_and_cases(self):
        self.start()
        self.learn()
        said = self.export().stdout
        self.assertIn("playbooks 1", said)
        self.assertIn("evaluation standards 1", said)
        self.assertIn("lessons 1", said)
        self.assertIn("cases 2", said)
        self.assertIn("taken out of the text in 2 places", said)
        with open(self.pack) as f:
            text = f.read()
        for kept_back in (
            OWNER,
            "Alder Kennels",
            "Hale",
            "4410",
            "mail.send",
            "client-contact",
            "in_coverage",
        ):
            self.assertNotIn(kept_back, text)
        pack = json.loads(text)
        self.assertEqual(pack["categories"][CAT]["case_kinds"], {"accepted": 1, "boundary": 1})
        self.assertNotIn("decides", pack["decisions"][0])
        self.assertEqual(pack["decisions"][0]["proposes"], ["role:" + ROLE])
        self.assertNotIn("is_told", pack["decisions"][0])  # the only party told was a person
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            self.assertEqual(json.loads(f.readlines()[-1])["type"], "pack_exported")

    def test_what_an_export_carries_lands_in_the_business_that_loads_it(self):
        self.start()
        self.learn()
        self.export()
        self.run_tool("pack", self.d, "check", "--domain", self.pack, ok=0)
        self.start_other("--domain", self.pack)
        self.run_tool("validate", self.other, ok=0)
        role = bdlc_load(os.path.join(self.other, "roles", ROLE + ".json"))
        routine = next(r for r in role["routines"] if r["category"] == CAT)
        self.assertTrue(routine["playbook"].startswith("List what is overdue."))
        self.assertEqual(
            (role["accountable_person"], role["guidance"], role["approval"]["approved_by"]), (THEIRS, [], "")
        )
        self.assertEqual(role["decisions"]["hands_up"], ["A reminder to a client in dispute"])
        es = bdlc_load(os.path.join(self.other, "evaluations", CAT + ".json"))
        self.assertEqual(
            (es["owner"], es["standard"], es["cases"]),
            (THEIRS, "Polite, exact, sent only for overdue invoices.", []),
        )
        self.assertEqual(es["case_kinds"], {"accepted": 1, "boundary": 1})
        acts = bdlc_load(os.path.join(self.other, "actions", SEAT + ".json"))["actions"]
        send = next(x for x in acts if x["name"] == "send-" + CAT)
        self.assertEqual((send["stakes"], send["reach"], send["in_coverage"]), (7, "one_party", False))
        self.assertNotIn("tool", send)
        seat = bdlc_load(os.path.join(self.other, "seats", SEAT + ".json"))
        self.assertEqual((seat["accountable_person"], seat["categories"][CAT]["level"]), (THEIRS, 0))
        # A role every business has stays outside the line the pack describes.
        roles = bdlc_load(os.path.join(self.other, "roles", "role-map.json"))["roles"]
        self.assertIsNone(next(r for r in roles if r["id"] == ROLE)["line"])
        # The rows of the decision rights are offered, and taken up by a person of this business.
        self.assertFalse(os.path.exists(os.path.join(self.other, "RIGHTS.json")))
        self.run_tool("rights", self.other, "--propose", "alder-way", "--by", THEIRS, ok=0)
        row = bdlc_load(os.path.join(self.other, "RIGHTS.json"))["decisions"][0]
        self.assertEqual((row["id"], row["decides"]), ("reminders", THEIRS))

    def test_an_export_can_be_limited_to_named_roles_and_kinds_of_task(self):
        self.start()
        self.learn()
        said = self.export("--role", ROLE, "--category", CAT).stdout
        self.assertIn("roles 1,", said)
        pack = bdlc_load(self.pack)
        self.assertEqual([r["id"] for r in pack["roles"]], [ROLE])
        self.assertEqual(list(pack["categories"]), [CAT])
        self.assertEqual({r["category"] for r in pack["roles"][0]["routines"]}, {CAT})
        os.remove(self.pack)
        self.assertIn("no such role", self.export("--role", "kennel-hand", ok=1).stderr)
        self.assertIn("no such kind of task", self.export("--category", "walks", ok=1).stderr)

    def test_an_export_is_a_listed_persons_act_and_overwrites_nothing(self):
        self.start()
        self.assertIn("a seat may not export a pack", self.export(ok=1, BDLC_ACTOR="seat:" + SEAT).stderr)
        self.assertFalse(os.path.exists(self.pack))
        self.export()
        self.assertIn("already exists", self.export(ok=1).stderr)
        inside = os.path.join(self.d, "workspace", "way.json")
        refused = self.run_tool(
            "pack", self.d, "export", "--out", inside, "--name", "alder-way", "--by", OWNER, ok=1
        )
        self.assertIn("outside the business folder", refused.stderr)
        refused = self.run_tool(
            "pack", self.d, "export", "--out", inside + "2", "--name", "common", "--by", OWNER, ok=1
        )
        self.assertIn("shipped with the kit", refused.stderr)

    def test_a_key_a_pack_does_not_have_is_an_error_and_never_dropped(self):
        self.start()
        pack = {
            "pack": "kennels",
            "layer": "line",
            "roles": [],
            "categories": {},
            "playbooks": {"confirm-stay": "Check the dates, then write."},
        }
        with open(self.pack, "w") as f:
            json.dump(pack, f)
        refused = self.run_tool("pack", self.d, "check", "--domain", self.pack, ok=1)
        self.assertIn("'playbooks' is not a field this file has", refused.stderr)
        self.run_tool("pack", self.d, "add", "--domain", self.pack, "--by", OWNER, ok=1)
        self.run_tool("init", self.other, "--owner", THEIRS, "--domain", self.pack, ok=1)
        self.assertFalse(os.path.exists(self.other))  # a pack that is refused leaves no folder behind

    def test_a_pack_does_not_overwrite_a_role_and_says_which_it_left(self):
        self.start()
        self.learn()
        self.export()
        self.start_other("--domain", "professional-services")
        said = self.run_tool("pack", self.other, "add", "--domain", self.pack, "--by", THEIRS, ok=0).stdout
        self.assertIn("already has the roles", said)
        self.assertIn(ROLE, said)
        role = bdlc_load(os.path.join(self.other, "roles", ROLE + ".json"))
        self.assertEqual(next(r for r in role["routines"] if r["category"] == CAT)["playbook"], "")


class Origin(TwoBusinesses):
    def setUp(self):
        super().setUp()
        self.start()
        self.learn()
        self.start_other("--domain", "professional-services")

    def theirs(self, rel):
        return bdlc_load(os.path.join(self.d, rel))

    def test_every_business_has_an_identity_of_its_own_and_marks_what_it_saves(self):
        here, there = (
            bdlc_load(os.path.join(x, "evaluations", CAT + ".json"))["business"] for x in (self.d, self.other)
        )
        self.assertTrue(here and there and here != there)
        es = self.theirs(f"evaluations/{CAT}.json")
        self.assertEqual({c["business"] for c in es["cases"]}, {here})
        self.assertEqual(self.theirs(f"roles/{ROLE}.json")["business"], here)

    def test_an_evaluation_set_from_another_business_is_refused(self):
        refused = self.put(self.other, f"evalset:{CAT}", self.theirs(f"evaluations/{CAT}.json"), THEIRS, ok=1)
        self.assertIn("comes from another business", refused.stderr)
        self.assertIn("pack FOLDER export", refused.stderr)
        self.assertEqual(bdlc_load(os.path.join(self.other, "evaluations", CAT + ".json"))["cases"], [])
        # The cases alone, moved into this business's own set, are refused in the same way.
        mixed = bdlc_load(os.path.join(self.other, "evaluations", CAT + ".json"))
        mixed["cases"] = self.theirs(f"evaluations/{CAT}.json")["cases"]
        refused = self.put(self.other, f"evalset:{CAT}", mixed, THEIRS, ok=1)
        self.assertIn("2 of its cases were collected there", refused.stderr)

    def test_cases_copied_in_by_hand_are_not_counted_as_this_businesss_real_cases(self):
        name = os.path.join("evaluations", CAT + ".json")
        shutil.copy(os.path.join(self.d, name), os.path.join(self.other, name))
        t = json.loads(self.run_tool("trust", self.other, "--seat", SEAT, "--category", CAT, "--json").stdout)
        real = next(c for c in t["checks"] if c["check"] == "evaluation set built from real cases")
        self.assertFalse(real["ok"])
        self.assertIn("collected in another business", real["detail"])
        self.assertIn("collected in another business", self.run_tool("validate", self.other, ok=1).stdout)
        q = json.loads(self.run_tool("quality", self.other, "--json").stdout)
        self.assertEqual(q["tested"]["with_real_cases"]["count"], 0)
        # In the business that collected them, the same cases count.
        t = json.loads(self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, "--json").stdout)
        real = next(c for c in t["checks"] if c["check"] == "evaluation set built from real cases")
        self.assertTrue(real["ok"])

    def test_a_role_pack_from_another_business_is_refused(self):
        role = self.theirs(f"roles/{ROLE}.json")
        refused = self.put(self.other, f"role:{ROLE}", role, THEIRS, ok=1)
        self.assertIn("comes from another business", refused.stderr)
        # With no origin stated, as from a folder made by an earlier kit, the accountable person gives it away.
        del role["business"]
        refused = self.put(self.other, f"role:{ROLE}", role, THEIRS, ok=1)
        self.assertIn(
            f"names '{OWNER}' as the accountable person, who is not a listed person here", refused.stderr
        )
        kept = bdlc_load(os.path.join(self.other, "roles", ROLE + ".json"))
        self.assertEqual((kept["accountable_person"], kept["guidance"]), (THEIRS, []))

    def test_a_set_with_no_origin_whose_owner_is_not_listed_here_is_refused(self):
        es = self.theirs(f"evaluations/{CAT}.json")
        del es["business"]
        for c in es["cases"]:
            del c["business"]
        refused = self.put(self.other, f"evalset:{CAT}", es, THEIRS, ok=1)
        self.assertIn(f"names '{OWNER}' as its owner, who is not a listed person here", refused.stderr)

    def test_a_folder_from_an_earlier_kit_states_no_origin_and_keeps_working(self):
        def earlier(doc):
            doc.pop("business", None)
            for c in doc.get("cases", []):
                c.pop("business", None)

        self.edit(f"evaluations/{CAT}.json", earlier)
        self.edit(f"roles/{ROLE}.json", earlier)
        self.assertNotIn("another business", self.run_tool("validate", self.d).stdout)
        t = json.loads(self.run_tool("trust", self.d, "--seat", SEAT, "--category", CAT, "--json").stdout)
        self.assertTrue(next(c for c in t["checks"] if c["check"].endswith("real cases"))["ok"])
        # The next change a person makes marks the document as this business's.
        self.put(self.d, f"evalset:{CAT}", self.theirs(f"evaluations/{CAT}.json"), OWNER)
        self.put(self.d, f"role:{ROLE}", self.theirs(f"roles/{ROLE}.json"), OWNER)
        es = self.theirs(f"evaluations/{CAT}.json")
        self.assertTrue(es["business"])
        self.assertEqual({c["business"] for c in es["cases"]}, {es["business"]})
        self.assertEqual(self.theirs(f"roles/{ROLE}.json")["business"], es["business"])


class KnownByName(TwoBusinesses):
    def custom(self):
        pack = {
            "pack": "kennels",
            "layer": "line",
            "roles": [
                {
                    "id": "kennel-desk",
                    "function": "Kennel desk",
                    "purpose": "Book stays",
                    "owns": ["bookings"],
                    "measure": "stays booked",
                    "counter_measure": "double bookings",
                    "routines": [
                        {
                            "id": "confirm",
                            "cadence": "daily",
                            "category": "stay-confirmation",
                            "token_budget": 2000,
                        }
                    ],
                    "skills": [{"id": "read-booking", "does": "Read a booking and list what it asks for"}],
                }
            ],
            "categories": {
                "stay-confirmation": {
                    "external": True,
                    "money": False,
                    "outcome_period_days": 7,
                    "counter_measure": "double bookings",
                    "fixed_rule_checks": ["The dates match the booking"],
                    "must_never_fail": ["Confirming a stay with no vaccination record"],
                }
            },
            "decisions": [
                {
                    "id": "refund-a-stay",
                    "about": "Refunding a stay",
                    "category": "stay-confirmation",
                    "proposes": ["role:kennel-desk"],
                }
            ],
        }
        with open(self.pack, "w") as f:
            json.dump(pack, f)

    def test_a_pack_loaded_from_a_file_is_known_by_name_after_the_file_has_gone(self):
        self.custom()
        self.run_tool("init", self.d, "--owner", OWNER, "--domain", self.pack, ok=0)
        os.remove(self.pack)
        self.assertEqual(os.listdir(os.path.join(self.d, "packs")), ["kennels.json"])
        self.run_tool("validate", self.d, ok=0)
        said = self.run_tool("rights", self.d, "--propose", "kennels", "--by", OWNER, ok=0).stdout
        self.assertIn("refund-a-stay", said)
        self.run_tool("pack", self.d, "check", "--domain", "kennels", ok=0)
        self.run_tool("pack", self.d, "add", "--domain", "kennels", "--by", OWNER, ok=0)

        def emptied(role):
            role["skills"] = []
            for r in role["routines"]:
                r["uses"] = []

        self.edit("roles/kennel-desk.json", emptied)
        offer = self.run_tool("briefcase", self.d, "--role", "kennel-desk", "--suggest", ok=0).stdout
        self.assertIn("read-booking", offer)
        unknown = self.run_tool("rights", self.d, "--propose", "catteries", "--by", OWNER, ok=1).stderr
        self.assertIn("Packs this business loaded from a file: kennels", unknown)

    def test_a_pack_added_later_from_a_file_is_kept_too_and_a_shipped_pack_is_not(self):
        self.custom()
        self.start()
        self.run_tool("pack", self.d, "add", "--domain", self.pack, "--by", OWNER, ok=0)
        os.remove(self.pack)
        self.assertEqual(os.listdir(os.path.join(self.d, "packs")), ["kennels.json"])
        self.run_tool("rights", self.d, "--propose", "kennels", "--by", OWNER, ok=0)
        self.run_tool(
            "validate", self.d, ok=1
        )  # the rights now wait for a signature, and nothing else is wrong
        self.assertEqual(self.run_tool("validate", self.d).stdout.count("\n"), 2)


class Qa(TwoBusinesses):
    def test_the_name_scrub_ignores_case_and_finds_first_names_and_possessives(self):
        self.start()
        self.learn()
        role = bdlc_load(os.path.join(self.d, "roles", ROLE + ".json"))
        routine = next(r for r in role["routines"] if r["category"] == CAT)
        routine["playbook"] = (
            "ada rowe signs it. ADA ROWE checks it. Ada Rowe's note. Ada's rule. ADA reviews. "
            "Rowe: ask first. Ada\nRowe\u2019s view. A Radar reading of the Adage."
        )
        self.put(self.d, f"role:{ROLE}", role, OWNER)
        self.export()
        with open(self.pack) as f:
            text = f.read()
        self.assertNotRegex(text, r"(?i)\bada\b")
        self.assertNotRegex(text, r"(?i)\browe\b")
        self.assertIn("[name removed]'s note", text)
        self.assertIn("A Radar reading of the Adage", text)  # a name inside an ordinary word is left

    def test_a_name_that_is_a_substring_of_an_ordinary_word_does_not_mangle_it(self):
        from core.export import patterns, without_names

        count = {"names": 0}
        got = without_names(
            {"a": ["Art says the article is about art.", "Part of the Artisan's cart"], "n": 3},
            ["Art"],
            count,
        )
        self.assertEqual(got["a"][0], "[name removed] says the article is about [name removed].")
        self.assertEqual(got["a"][1], "Part of the Artisan's cart")
        self.assertEqual(got["n"], 3)
        self.assertEqual(count["names"], 2)
        found = without_names("Art Lee and art lee, Lee's desk, ART LEE, Leeds", ["Art Lee"], {"names": 0})
        self.assertEqual(
            found, "[name removed] and [name removed], [name removed]'s desk, [name removed], Leeds"
        )
        self.assertEqual(len(patterns(["Art"])), 1)

    def test_a_pack_name_follows_one_rule_and_cannot_be_a_shipped_pack(self):
        self.start()
        for name in ("core", "Core", "common", "caf\u00e9", "a\x00b", "-x", "x" * 65, "has space"):
            pack = {"pack": name, "layer": "line", "roles": [], "categories": {}}
            with open(self.pack, "w") as f:
                json.dump(pack, f)
            refused = self.run_tool("pack", self.d, "check", "--domain", self.pack, ok=1)
            self.assertRegex(refused.stderr, "not allowed|shipped with the kit")
            self.run_tool("pack", self.d, "add", "--domain", self.pack, "--by", OWNER, ok=1)
        self.assertEqual(
            os.listdir(os.path.join(self.d, "packs")) if os.path.isdir(os.path.join(self.d, "packs")) else [],
            [],
        )
        with open(self.pack, "w") as f:
            json.dump({"pack": "Alder_way-2.1", "layer": "line", "roles": [], "categories": {}}, f)
        self.run_tool("pack", self.d, "check", "--domain", self.pack, ok=0)

    def test_a_pack_that_is_added_lists_each_category_once_in_what_it_says_and_what_it_records(self):
        self.run_tool("init", self.d, "--lite", "--owner", OWNER, ok=0)
        said = self.run_tool(
            "pack", self.d, "add", "--domain", "software-subscription", "--by", OWNER, ok=0
        ).stdout
        listed = said.split("task categories ")[1].split(". Nothing")[0]
        cats = eval(listed)
        self.assertEqual(len(cats), len(set(cats)))
        self.assertIn("content-drafts", cats)
        applied = [e for e in self.records() if e["type"] == "pack_applied"][-1]
        self.assertEqual(len(applied["added"]["categories"]), len(set(applied["added"]["categories"])))

    def records(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(x) for x in f if x.strip()]

    def test_an_export_that_cannot_be_written_says_so_and_why(self):
        self.start()
        out = os.path.join(self.tmp, "a-file")
        with open(out, "w") as f:
            f.write("x")
        bad = os.path.join(out, "way.json")  # a folder cannot be made under a file
        p = self.run_tool("pack", self.d, "export", "--out", bad, "--name", "alder-way", "--by", OWNER, ok=1)
        self.assertIn("could not be written", p.stderr)
        self.assertNotIn("not in the form", p.stderr)
        self.assertFalse([e for e in self.records() if e["type"] == "pack_exported"])

    def test_a_person_who_is_not_listed_is_told_who_is(self):
        self.start()
        refused = self.run_tool("brief", self.d, "--person", "Ghost", ok=1)
        self.assertIn(f"Listed: {OWNER}", refused.stderr)

    def test_the_local_page_checks_the_folder_and_the_port_at_the_start(self):
        import socket

        refused = self.run_tool("hud", os.path.join(self.tmp, "nowhere"), "--port", "0", ok=1)
        self.assertIn("is not a business folder", refused.stderr)
        self.assertNotIn("Traceback", refused.stderr)
        self.start()
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            taken.listen()
            busy = self.run_tool("hud", self.d, "--port", str(taken.getsockname()[1]), ok=1)
        self.assertIn("is in use", busy.stderr)
        self.assertNotIn("Traceback", busy.stderr)
