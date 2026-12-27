# SPDX-License-Identifier: Apache-2.0
"""The desk's read-only views: the rehearsal table, the wiring audit and the ontology, and the pack
export action. Each route answers a GET only, under the same token and host rules as every other.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_desk as td  # noqa: E402


class DeskViews(td.Desk):
    def get(self, path):
        status, raw = self.ask(path)
        self.assertEqual(status, 200, raw)
        return json.loads(raw)

    def seated(self):
        self.set_up(connect=False)
        return self.state()["seats"][0]["id"]

    def test_the_views_need_the_token_and_the_desks_own_name(self):
        seat = self.seated()
        for path in (f"/api/rehearse?seat={seat}", "/api/wiring", "/api/ontology"):
            self.assertEqual(self.ask(path, token=False)[0], 403, path)
            self.assertEqual(self.ask(path, token="wrong")[0], 403, path)
            self.assertEqual(self.ask(path, host="evil.example")[0], 403, path)
        # a change is not accepted by these addresses
        for path in ("/api/rehearse", "/api/wiring", "/api/ontology"):
            self.assertEqual(self.ask(path, {"x": 1})[0], 404, path)

    def test_a_rehearsal_lists_every_action_at_every_level_and_records_nothing(self):
        seat = self.seated()
        before = self.ask("/api/state")[1]
        got = self.get(f"/api/rehearse?seat={seat}")
        self.assertTrue(got["ok"] and got["rehearsal"] and not got["recorded"])
        self.assertTrue(got["rows"])
        for row in got["rows"]:
            self.assertEqual([a["level"] for a in row["answers"]][0], 0)
            self.assertIn(row["current_level"], [a["level"] for a in row["answers"]])
            self.assertTrue(all(a["decision"] and a["reasons"] for a in row["answers"]))
        self.assertEqual(self.ask("/api/state")[1], before)

    def test_a_rehearsal_for_a_seat_that_is_not_there_or_not_a_name_is_refused(self):
        self.seated()
        for bad in ("nobody", "", "../x", "a b", "--json"):
            got = self.get("/api/rehearse?seat=" + bad.replace(" ", "%20"))
            self.assertFalse(got["ok"], bad)

    def test_the_wiring_view_groups_what_the_command_finds_under_its_headings(self):
        self.seated()
        got = self.get("/api/wiring")
        self.assertTrue(got["ok"])
        self.assertEqual([k for k, _ in got["heads"]][:2], ["faults", "notices"])
        for key, _ in got["heads"]:
            for item in got[key]:
                self.assertTrue(item["file"] and item["message"])

    def test_the_ontology_view_shows_kinds_personal_data_and_what_waits(self):
        self.seated()
        got = self.get("/api/ontology")
        self.assertTrue(got["ok"] and got["kinds"])
        self.assertTrue(any(k["personal_data"] for k in got["kinds"]))
        self.assertEqual(got["pending"], [])
        self.run_tool("ontology", self.d, "propose", "--kind", "widget", "--by", td.OWNER, ok=0)
        got = self.get("/api/ontology")
        self.assertEqual(got["pending"], ["widget"])

    def test_a_pack_is_exported_beside_the_folder_under_a_checked_name(self):
        self.seated()
        for bad in ("../x", "a b", "--out=x", ""):
            self.assertFalse(self.act("pack_export", name=bad)["ok"], bad)
        shown = self.ask("/api/preview", {"action": "pack_export", "fields": {"name": "my-pack"}})
        said = json.loads(shown[1])
        self.assertTrue(said["ok"] and " export " in said["command"] and "bdlc.py pack " in said["command"])
        self.assertFalse(self.act("pack_export", origin="assistant", name="my-pack")["ok"])
        out = os.path.join(os.path.dirname(os.path.realpath(self.d)), "my-pack.pack.json")
        got = self.act("pack_export", name="my-pack")
        self.assertTrue(got["ok"], got)
        self.assertTrue(os.path.exists(out))
        self.assertFalse(self.act("pack_export", name="my-pack")["ok"])  # it will not overwrite
        os.remove(out)


def load_tests(loader, tests, pattern):
    """Only the tests written here, not the ones this class inherits from the desk's own tests."""
    suite = unittest.TestSuite()
    suite.addTests(DeskViews(n) for n in vars(DeskViews) if n.startswith("test_"))
    return suite


if __name__ == "__main__":
    unittest.main()
