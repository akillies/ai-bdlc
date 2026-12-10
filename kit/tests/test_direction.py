"""The direction layer: from the year to the day.

Run: python3 -m unittest discover kit/tests
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_bdlc import CAT, OWNER, SEAT, SECOND, Base  # noqa: E402


class Direction(Base):
    def plan(self, **over):
        p = {
            "period": "2027-Q1",
            "research_floor": 0.1,
            "drift_margin": 0.15,
            "portfolios": {"run": 0.5, "grow": 0.25, "research": 0.2, "reserve": 0.05},
            "goals": [
                {
                    "id": "y-retainers",
                    "horizon": "year",
                    "period": "2027",
                    "parent": "bet:0",
                    "title": "Half of revenue on retainer",
                    "portfolio": "grow",
                    "owner": OWNER,
                    "intended_share": 0.6,
                    "measure": {"name": "retainer share", "target": 0.5, "actual": 0.2},
                },
                {
                    "id": "q-ten",
                    "horizon": "quarter",
                    "period": "2027-Q1",
                    "parent": "y-retainers",
                    "title": "Ten retainer clients",
                    "portfolio": "grow",
                    "owner": OWNER,
                    "intended_share": 0.6,
                    "measure": {"name": "retainer clients", "target": 10, "actual": 4},
                },
                {
                    "id": "w-offers",
                    "horizon": "week",
                    "period": "2027-W02",
                    "parent": "q-ten",
                    "title": "Send five retainer offers",
                    "portfolio": "grow",
                    "owner": SECOND,
                    "measure": {"name": "offers sent", "target": 5},
                },
                {
                    "id": "y-lab",
                    "horizon": "year",
                    "period": "2027",
                    "parent": "bet:0",
                    "title": "One new offer tested",
                    "portfolio": "research",
                    "owner": OWNER,
                    "intended_share": 0.4,
                    "measure": {"name": "offers tested", "target": 1},
                },
            ],
            "approval": {"approved_by": "", "approved_on": ""},
        }
        p.update(over)
        return p

    def run_tool(self, *args, **kw):
        """A plan weighs on the list only as approved, so each plan a test saves is then signed."""
        out = super().run_tool(*args, **kw)
        if args[:1] == ("put",) and args[2:3] == ("plan",) and kw.get("ok") == 0:
            super().run_tool("sign", self.d, "plan", "--by", OWNER, ok=0)
        return out

    def record(self):
        with open(os.path.join(self.d, "record", "decisions.jsonl")) as f:
            return [json.loads(line) for line in f if line.strip()]

    def close_forecasts(self, tag, forecast, realized, proposer=SECOND, n=3, lever="sales"):
        """Earlier work on one lever, each piece on the list and then closed by someone other than its proposer."""
        for i in range(n):
            self.tick()
            item = {
                "id": f"{tag}-{i}",
                "title": "Earlier work",
                "lane": "keep-the-lights-on",
                "serves": "lights-on",
                "compass_fit": 1,
                "contribution": forecast,
                "capacity": 1,
                "proposed_by": proposer,
                "lever": lever,
            }
            self.edit("PRIORITIES.json", lambda p, item=item: p["items"].append(item))
            self.run_tool(
                "close-forecast",
                self.d,
                "--item",
                item["id"],
                "--realized",
                str(realized),
                "--by",
                OWNER,
                ok=0,
            )
            self.edit("PRIORITIES.json", lambda p: p["items"].pop())

    def setup_business(self, **over):
        self.init()
        self.edit(
            "COMPASS.json",
            lambda c: c["where_we_are_heading"]["bets"].append(
                {"bet": "Retainers over projects", "kill_criterion": "Fewer than five by June"}
            ),
        )
        self.edit(
            "PRIORITIES.json",
            lambda p: p.update(
                mode="calculated",
                items=[
                    {
                        "id": "offers",
                        "title": "Draft five retainer offers",
                        "lane": "grow-the-business",
                        "serves": "w-offers",
                        "compass_fit": 1,
                        "contribution": 9000,
                        "capacity": 1,
                    },
                    {
                        "id": "prototype",
                        "title": "Prototype the review pack",
                        "lane": "grow-the-business",
                        "serves": "y-lab",
                        "compass_fit": 0.75,
                        "contribution": 20000,
                        "capacity": 1,
                    },
                    {
                        "id": "books",
                        "title": "Close the month",
                        "lane": "keep-the-lights-on",
                        "serves": "lights-on",
                        "compass_fit": 1,
                        "contribution": 2000,
                        "capacity": 1,
                    },
                ],
            ),
        )
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(self.plan(**over)), ok=0)

    def test_every_goal_answers_upward_and_every_item_serves_a_goal(self):
        self.setup_business()
        self.run_tool("validate", self.d, ok=0)
        bad = self.plan()
        bad["goals"][1]["parent"] = "nowhere"
        bad["goals"][0]["parent"] = None
        bad["goals"][2]["owner"] = "Nobody Listed"
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(bad), ok=0)
        out = self.run_tool("validate", self.d, ok=1).stdout
        for want in ("must name a Compass bet", "names a parent that does not exist", "not a listed person"):
            self.assertIn(want, out)
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(self.plan()), ok=0)
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"].append({"id": "stray", "title": "Something", "lane": "grow-the-business"}),
        )
        self.assertIn("must say which goal it serves", self.run_tool("validate", self.d, ok=1).stdout)

    def test_a_business_with_no_plan_is_not_held_to_one(self):
        self.init()
        self.edit(
            "PRIORITIES.json",
            lambda p: p.update(items=[{"id": "a", "title": "A", "lane": "grow-the-business", "tier": 2}]),
        )
        self.run_tool("validate", self.d, ok=0)

    def test_research_keeps_its_floor_unless_an_emergency_is_declared(self):
        self.setup_business()
        low = self.plan(portfolios={"run": 0.7, "grow": 0.25, "research": 0.0, "reserve": 0.05})
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(low), ok=0)
        self.assertIn("research is below its floor", self.run_tool("validate", self.d, ok=1).stdout)
        low["emergency"] = {"declared_by": OWNER, "until": "2027-03-01T00:00:00", "reason": "two late payers"}
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(low), ok=0)
        self.run_tool("validate", self.d, ok=0)
        bad = self.plan(portfolios={"run": 0.9, "grow": 0.3, "research": 0.2, "reserve": 0.05})
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(bad), ok=0)
        self.assertIn("must add up to 1", self.run_tool("validate", self.d, ok=1).stdout)

    def test_the_score_weighs_customer_voice_entropy_and_calibration(self):
        self.setup_business()
        base = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
        before = {i["id"]: i["priority"] for i in base["ranked"]}
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"][0].update(customer_voice=1.5, entropy_tax=0.2),
        )

        def after():
            ranked = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]
            return {i["id"]: i["priority"] for i in ranked}

        # A figure the proposer states alone moves nothing, and the list cannot be signed with it.
        self.assertEqual(after()["offers"], before["offers"])
        self.assertIn("confirm these figures with `score`", self.run_tool("validate", self.d, ok=1).stdout)
        self.assertIn(
            "cannot be signed", self.run_tool("sign", self.d, "priorities", "--by", OWNER, ok=1).stderr
        )
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(proposed_by=SECOND, scored_by=SECOND))
        self.assertEqual(after()["offers"], before["offers"])
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(scored_by="Nobody Listed"))
        self.assertEqual(after()["offers"], before["offers"])
        self.assertIn("not a listed person", self.run_tool("validate", self.d, ok=1).stdout)
        # A colleague's name typed onto the item confirms nothing. The colleague confirms it, on the record.
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(scored_by=OWNER), score=False)
        self.assertEqual(after()["offers"], before["offers"])
        refused = self.run_tool("score", self.d, "--item", "offers", "--by", SECOND, ok=1)
        self.assertIn("someone other than the person who proposed it", refused.stderr)
        self.run_tool("score", self.d, "--item", "offers", "--by", OWNER, ok=0)
        self.assertEqual(after()["offers"], round(before["offers"] * 1.5 * 0.8, 2))
        self.run_tool("validate", self.d, ok=0)
        # The confirmation covers the item it was given for. New work under the same name is not covered.
        self.edit(
            "PRIORITIES.json", lambda p: p["items"][0].update(title="Something else entirely"), score=False
        )
        self.assertEqual(after()["offers"], before["offers"])
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(title="Retainer offers"))
        # The confirmation covers the figures as they stood. Change one and it is given again.
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"][0].update(entropy_tax=0.0, customer_voice=1.4),
            score=False,
        )
        self.assertEqual(after()["offers"], before["offers"])
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(entropy_tax=0.2, customer_voice=1.5))
        self.assertEqual(after()["offers"], round(before["offers"] * 1.5 * 0.8, 2))
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(calibration=1.3))
        self.assertEqual(after()["offers"], round(before["offers"] * 1.5 * 0.8, 2))
        self.assertIn("cannot be stated", self.run_tool("validate", self.d, ok=1).stdout)
        self.edit("PRIORITIES.json", lambda p: p["items"][0].pop("calibration"))
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(customer_voice=3))
        self.assertIn("above maximum", self.run_tool("validate", self.d, ok=1).stdout)

    def test_the_list_follows_the_portfolios_and_a_dropped_goal_parks_its_work(self):
        self.setup_business()
        r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
        self.assertEqual(
            [(i["id"], i["portfolio"]) for i in r["ranked"]],
            [("books", "run"), ("offers", "grow"), ("prototype", "research")],
        )
        # A share of effort is a budget. Run work does not all come before grow work: the flat list
        # gives each portfolio about its share of the places, and each portfolio keeps its own ranking.
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"].extend(
                {
                    "id": f"chore-{n}",
                    "title": "Tidy the stores",
                    "lane": "keep-the-lights-on",
                    "serves": "lights-on",
                    "compass_fit": 1,
                    "contribution": 50 - n,
                    "capacity": 1,
                }
                for n in range(3)
            ),
        )
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"].append(
                {
                    "id": "surprise",
                    "title": "A request nobody planned for",
                    "lane": "grow-the-business",
                    "serves": "unplanned",
                    "compass_fit": 1,
                    "contribution": 10,
                    "capacity": 1,
                }
            ),
        )
        r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
        order = [i["id"] for i in r["ranked"]]
        self.assertLess(order.index("offers"), order.index("chore-0"))  # 9,000 of grow before 50 of run
        self.assertLess(order.index("prototype"), order.index("chore-1"))
        run = [i["id"] for i in r["ranked"] if i["portfolio"] == "run"]
        self.assertEqual(run, ["books", "chore-0", "chore-1", "chore-2"])  # ranked inside its portfolio
        self.assertEqual(next(i for i in r["ranked"] if i["id"] == "surprise")["portfolio"], "reserve")
        text = self.run_tool("rank", self.d, ok=0).stdout
        self.assertIn("Ranked: run, 50% of effort", text)
        self.assertIn("Ranked: grow, 25% of effort", text)
        self.edit("PRIORITIES.json", lambda p: p.update(items=p["items"][:3]))
        self.assertNotEqual(
            self.run_tool(
                "checkpoint", self.d, "--goal", "y-lab", "--decision", "stop", "--by", SEAT, "--reason", "x"
            ).returncode,
            0,
        )
        self.run_tool(
            "checkpoint",
            self.d,
            "--goal",
            "y-lab",
            "--decision",
            "stop",
            "--by",
            OWNER,
            "--reason",
            "No capacity this year",
            ok=0,
        )
        self.run_tool(
            "sign", self.d, "plan", "--by", OWNER, ok=0
        )  # the plan changed, so it is approved again
        r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
        self.assertEqual([i["id"] for i in r["parked"]], ["prototype"])
        self.assertIn("dropped or moved", r["parked"][0]["why"])

    def test_effort_is_counted_against_intent_and_drift_needs_a_decision(self):
        self.setup_business()
        self.log("effort", "--item", "offers", "--hours", "2")
        self.tick()
        self.log("effort", "--item", "prototype", "--hours", "14")
        self.tick()
        self.log("effort", "--item", "books", "--hours", "4")
        rows = {
            r["goal"]: r for r in json.loads(self.run_tool("plan", self.d, "--json", ok=0).stdout)["drift"]
        }
        self.assertEqual(
            rows["y-retainers"]["actual"], 0.1
        )  # two of twenty hours, against sixty percent intended
        self.assertEqual(rows["y-lab"]["actual"], 0.7)
        self.assertTrue(rows["y-retainers"]["flag"] and rows["y-lab"]["flag"])
        self.assertTrue(rows["(unaligned)"]["flag"])  # a fifth of effort went on work that serves no goal
        watch = self.run_tool("watch", self.d, ok=0).stdout
        self.assertIn("DRIFT y-retainers", watch)
        self.assertIn("y-retainers", self.run_tool("plan", self.d, ok=0).stdout)
        self.assertNotEqual(
            self.run_tool(
                "checkpoint", self.d, "--goal", "y-retainers", "--decision", "continue", "--by", OWNER
            ).returncode,
            0,
        )
        self.run_tool(
            "checkpoint",
            self.d,
            "--goal",
            "y-retainers",
            "--decision",
            "continue",
            "--by",
            OWNER,
            "--reason",
            "Offers go out next week",
            ok=0,
        )
        self.assertNotIn("DRIFT y-retainers", self.run_tool("watch", self.d, ok=0).stdout)

    def test_new_money_or_compute_is_proposed_by_share_and_decided_by_a_person(self):
        self.setup_business()
        self.edit(
            "roles/role-map.json",
            lambda r: [x.update(portfolio="grow") for x in r["roles"] if x["id"] in ("sales", "marketing")],
        )
        p = json.loads(
            self.run_tool("allocate", self.d, "--amount", "100000", "--event", "investment", ok=0).stdout
        )
        self.assertEqual(
            p["proposal"]["by_portfolio"],
            {"run": 50000.0, "grow": 25000.0, "research": 20000.0, "reserve": 5000.0},
        )
        self.assertNotEqual(
            self.run_tool(
                "allocate",
                self.d,
                "--amount",
                "1000000",
                "--currency",
                "tokens",
                "--decide",
                "--by",
                SEAT,
                "--reason",
                "x",
            ).returncode,
            0,
        )
        self.assertNotEqual(
            self.run_tool(
                "allocate",
                self.d,
                "--amount",
                "1",
                "--share",
                "research=0",
                "--share",
                "run=0.7",
                "--decide",
                "--by",
                OWNER,
                "--reason",
                "x",
            ).returncode,
            0,
        )
        self.run_tool(
            "allocate",
            self.d,
            "--amount",
            "1000000",
            "--currency",
            "tokens",
            "--decide",
            "--by",
            OWNER,
            "--reason",
            "Seed round closed",
            "--event",
            "investment",
            ok=0,
        )
        with open(os.path.join(self.d, "seats", "sales-seat.json")) as f:
            self.assertEqual(
                json.load(f)["limits"]["tokens_per_week"], 125000
            )  # grow gets a quarter, shared by two seats
        self.run_tool("verify", self.d, ok=0)

    def test_vital_signs_have_bands_and_silence_is_noticed(self):
        self.setup_business()
        doc = {
            "signals": [
                {
                    "id": "complaints",
                    "kind": "complaints",
                    "source": "support inbox",
                    "band": {"high": 3},
                    "stale_after_days": 7,
                },
                {
                    "id": "brand-temp",
                    "kind": "brand",
                    "source": "monthly client pulse",
                    "persona": "owner-operator",
                    "band": {"low": 0.6},
                },
            ]
        }
        self.run_tool("put", self.d, "signals", "--by", OWNER, stdin=json.dumps(doc), ok=0)
        self.assertIn("no reading yet", self.run_tool("watch", self.d, ok=0).stdout)
        self.assertNotEqual(
            self.run_tool(
                "signal", self.d, "read", "--id", "complaints", "--value", "5", "--by", SEAT
            ).returncode,
            0,
        )
        self.assertIn(
            "outside its band",
            self.run_tool(
                "signal", self.d, "read", "--id", "complaints", "--value", "5", "--by", OWNER, ok=0
            ).stdout,
        )
        self.run_tool("signal", self.d, "read", "--id", "complaints", "--value", "1", "--by", OWNER, ok=0)
        self.tick(days=9)
        self.assertIn("silent for 9 days", self.run_tool("watch", self.d, ok=0).stdout)

    def test_an_experiment_has_a_measure_a_budget_a_stop_rule_and_a_decision(self):
        self.setup_business()
        thin = {
            "experiments": [
                {
                    "id": "subject-lines",
                    "kind": "split-test",
                    "hypothesis": "A plain subject line gets more replies",
                    "variants": ["plain", "clever"],
                    "owner": OWNER,
                }
            ]
        }
        self.assertIn(
            "missing",
            self.run_tool("put", self.d, "experiments", "--by", OWNER, stdin=json.dumps(thin)).stderr,
        )
        full = {
            "experiments": [
                dict(
                    thin["experiments"][0],
                    measure="reply rate",
                    counter_measure="unsubscribes",
                    budget={"money": 200, "tokens": 50000},
                    stop_rule="stop if unsubscribes double",
                    ends="2027-01-20T00:00:00",
                    status="running",
                    goal="q-ten",
                    persona="owner-operator",
                )
            ]
        }
        self.run_tool("put", self.d, "experiments", "--by", OWNER, stdin=json.dumps(full), ok=0)
        self.run_tool(
            "experiment",
            self.d,
            "result",
            "--id",
            "subject-lines",
            "--variant",
            "plain",
            "--value",
            "0.12",
            "--counter",
            "0.01",
            "--by",
            OWNER,
            ok=0,
        )
        self.tick(days=20)
        self.assertIn("past its end date", self.run_tool("watch", self.d, ok=0).stdout)
        self.run_tool(
            "experiment",
            self.d,
            "decide",
            "--id",
            "subject-lines",
            "--decision",
            "keep",
            "--by",
            OWNER,
            "--reason",
            "Plain subject lines doubled replies",
            ok=0,
        )
        self.assertNotIn("past its end date", self.run_tool("watch", self.d, ok=0).stdout)
        self.assertIn(
            "Plain subject lines doubled replies", self.run_tool("lessons", self.d, "list", ok=0).stdout
        )

    def test_inputs_are_computed_from_the_record_and_forecasts_are_judged_by_lever_on_evidence(self):
        self.setup_business()
        self.run_tool(
            "put",
            self.d,
            "signals",
            "--by",
            OWNER,
            stdin=json.dumps(
                {
                    "signals": [
                        {
                            "id": "retainer-requests",
                            "kind": "voice",
                            "source": "sales calls",
                            "band": {"high": 2},
                        }
                    ]
                }
            ),
            ok=0,
        )
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"][0].update(
                responds_to="retainer-requests", owner=OWNER, proposed_by=SECOND, lever="sales"
            ),
        )
        # The signals an item answers are its proposer's choice. Alone they move nothing.
        self.run_tool(
            "signal", self.d, "read", "--id", "retainer-requests", "--value", "6", "--by", OWNER, ok=0
        )
        alone = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]
        self.assertEqual(next(i for i in alone if i["id"] == "offers")["priority"], 9000.0)
        self.assertIn("responds_to", self.run_tool("validate", self.d, ok=1).stdout)
        self.run_tool(
            "signal", self.d, "read", "--id", "retainer-requests", "--value", "1", "--by", OWNER, ok=0
        )
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(scored_by=OWNER))

        def offers():
            r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
            return next(i for i in r["ranked"] if i["id"] == "offers")

        base = offers()
        self.assertEqual(base["priority"], 9000.0)
        # Customers start asking: the signal leaves its band, and the item that responds to it rises.
        self.run_tool(
            "signal", self.d, "read", "--id", "retainer-requests", "--value", "6", "--by", OWNER, ok=0
        )
        self.assertEqual(offers()["priority"], 13500.0)
        self.assertIn("outside its band", offers()["inputs"]["customer_voice"]["from"])
        # Three forecasts on the lever closed at half of what was promised. That is shown and moves nothing:
        # three cannot tell bias from chance, and the record keeps the lever, never the person.
        self.close_forecasts("past", 1000, 500)
        self.assertEqual(offers()["inputs"]["calibration"]["value"], 1.0)
        self.assertIn("realized 50%", offers()["inputs"]["calibration"]["from"])
        self.assertEqual(offers()["priority"], 13500.0)
        closed = [e for e in self.record() if e["type"] == "forecast_closed"]
        self.assertTrue(all(e["lever"] == "sales" and "proposed_by" not in e for e in closed))
        self.close_forecasts("more", 1000, 500, n=7)
        self.assertEqual(offers()["inputs"]["calibration"]["value"], 1.0)
        self.assertIn("reported, not applied: 10 closed forecasts", offers()["inputs"]["calibration"]["from"])
        self.assertEqual(offers()["priority"], 13500.0)
        # A forecast is closed only for an item whose proposer is a listed person.
        ghost = {"id": "ghost", "title": "Never real", "lane": "grow-the-business", "serves": "unplanned"}
        ghost.update(compass_fit=1, capacity=1, contribution=10**7, lever="sales", proposed_by="x")
        self.edit("PRIORITIES.json", lambda p: p["items"].append(ghost))
        refused = self.run_tool(
            "close-forecast", self.d, "--item", "ghost", "--realized", "0", "--by", OWNER, ok=1
        )
        self.assertIn("listed proposer", refused.stderr)

    def test_work_aimed_at_an_overloaded_person_carries_a_tax(self):
        self.to_junior()
        self.edit(
            "COMPASS.json",
            lambda c: c["where_we_are_heading"]["bets"].append({"bet": "b", "kill_criterion": "k"}),
        )
        self.edit(
            "PRIORITIES.json",
            lambda p: p.update(
                mode="calculated",
                items=[
                    {
                        "id": "x",
                        "title": "X",
                        "lane": "grow-the-business",
                        "compass_fit": 1,
                        "contribution": 1000,
                        "capacity": 1,
                        "owner": OWNER,
                    }
                ],
            ),
        )
        self.edit("roles/role-map.json", lambda r: r["people"][0].update(approval_cap=10))
        for n in range(4):
            self.tick()
            self.gate(reach="internal", stakes=2, summary=f"item {n}")
        r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"][0]
        self.assertEqual(r["inputs"]["entropy_tax"]["value"], 0.2)  # four of ten decisions waiting, halved
        self.assertEqual(r["priority"], 800.0)

    def position(self, **econ):
        e = {
            "revenue_run_rate": 600000,
            "cost_to_run": 520000,
            "cash": 90000,
            "runway_floor_months": 3,
            "average_sale": 12000,
            "hour_cost": 80,
        }
        e.update(econ)
        return {
            "market": {"serviceable": 40000000, "share_target": 0.03, "source": "provincial registry count"},
            "economics": e,
            "value_proposition": {
                "for": "owner-run trades firms",
                "we": "close the month in five days",
                "unlike": "a yearly accountant",
                "because": "we hold their books every week",
            },
            "advantages": [
                {
                    "id": "case-library",
                    "kind": "structural",
                    "what": "Ten years of marked client cases",
                    "evidence": "No local competitor has them",
                }
            ],
            "chain": [
                {
                    "stage": "attention",
                    "lever": "marketing",
                    "unit": "enquiries",
                    "capacity_per_month": 60,
                    "converts": 0.25,
                },
                {
                    "stage": "proposals",
                    "lever": "sales",
                    "unit": "proposals",
                    "capacity_per_month": 12,
                    "converts": 0.5,
                },
                {
                    "stage": "delivery",
                    "lever": "delivery",
                    "unit": "engagements",
                    "capacity_per_month": 10,
                    "converts": 1.0,
                },
            ],
            "approval": {"approved_by": "", "approved_on": ""},
        }

    def pos(self):
        return json.loads(self.run_tool("position", self.d, "--json", ok=0).stdout)

    def test_the_target_reverses_into_what_each_month_and_week_must_produce(self):
        self.setup_business()
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(self.position()), ok=0)
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        p = self.pos()
        # Sustaining needs 520,000. Three percent of a 40,000,000 market is 1,200,000, which is the larger, so it is the target.
        self.assertEqual(
            (p["mode"], p["target"], p["gap"], p["share_now"]), ("grow", 1200000.0, 600000.0, 0.015)
        )
        # 1,200,000 a year at 12,000 a sale is 8.3 engagements a month, 16.7 proposals, 66.7 enquiries.
        self.assertEqual(
            [(r["stage"], r["needed_per_month"]) for r in p["chain"]],
            [("attention", 66.7), ("proposals", 16.7), ("delivery", 8.3)],
        )
        self.assertEqual(p["chain"][1]["needed_per_week"], 3.8)
        # Proposals are at 139 percent of capacity: sales is the constraint, and marketing sits upstream of it.
        self.assertEqual(
            (p["constraint"]["lever"], p["constraint"]["load"], p["constraint"]["upstream"]),
            ("sales", 1.39, ["marketing"]),
        )

    def test_a_business_sustains_itself_before_it_grows(self):
        self.setup_business()
        self.run_tool(
            "put",
            self.d,
            "position",
            "--by",
            OWNER,
            stdin=json.dumps(self.position(revenue_run_rate=400000, cash=20000)),
            ok=0,
        )
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        p = self.pos()
        self.assertEqual(
            (p["mode"], p["runway_months"]), ("survive", 2.0)
        )  # losing 10,000 a month with 20,000 in the bank
        self.assertIn("SURVIVE: runway is 2.0 months", self.run_tool("watch", self.d, ok=0).stdout)
        plan = self.plan(emergency={"declared_by": OWNER, "until": "2099-01-01T00:00:00", "reason": "runway"})
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(plan), ok=0)
        self.assertNotIn("SUSTAIN", self.run_tool("watch", self.d, ok=0).stdout)
        self.run_tool(
            "put",
            self.d,
            "position",
            "--by",
            OWNER,
            stdin=json.dumps(self.position(revenue_run_rate=500000)),
            ok=0,
        )
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        self.assertEqual(self.pos()["mode"], "sustain")

    def test_urgency_is_counted_once_and_a_stated_figure_needs_a_second_person(self):
        self.setup_business()

        def offers():
            r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
            return next(i for i in r["ranked"] + r["parked"] if i["id"] == "offers")

        # Urgency is what a week of waiting costs, over the four weeks an item waits if not started.
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(contribution=1900, urgency_per_week=600))
        self.assertEqual(offers()["priority"], 1900 + 600 * 4)
        # The cost of waiting is then in the value, so a market signal does not count it again.
        signals = {
            "signals": [
                {
                    "id": "rival",
                    "kind": "competition",
                    "source": "price check",
                    "moves": "environment",
                    "band": {"low": 0.9},
                }
            ]
        }
        self.run_tool("put", self.d, "signals", "--by", OWNER, stdin=json.dumps(signals), ok=0)
        self.run_tool("signal", self.d, "read", "--id", "rival", "--value", "0.5", "--by", OWNER, ok=0)
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"][0].update(responds_to="rival", proposed_by=SECOND, scored_by=OWNER),
        )
        self.assertIn("already counted", offers()["inputs"]["market_force"]["from"])
        # Stated urgency cancels a tailwind and never a headwind: a cent of urgency cannot buy back a cut.
        signals["signals"][0]["factor"] = 0.5
        self.run_tool("put", self.d, "signals", "--by", OWNER, stdin=json.dumps(signals), ok=0)
        self.run_tool("signal", self.d, "read", "--id", "rival", "--value", "0.5", "--by", OWNER, ok=0)
        self.assertEqual(offers()["inputs"]["market_force"]["value"], 0.5)
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(urgency_per_week=0.01))
        self.assertEqual(offers()["inputs"]["market_force"]["value"], 0.5)
        self.edit(
            "PRIORITIES.json", lambda p: [p["items"][0].pop(k) for k in ("urgency_per_week", "responds_to")]
        )
        # Work that loses money is parked with its reason, whatever urgency is claimed for it.
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(contribution=-100, urgency_per_week=30))
        self.assertEqual(offers()["why"], "no positive value")
        self.edit("PRIORITIES.json", lambda p: p["items"][0].pop("urgency_per_week"))
        # A judgment names who gave it, and that person is not the item's proposer.
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"][0].update(contribution=4800, team_judgment=0.2, proposed_by=SECOND),
        )
        self.edit(
            "PRIORITIES.json", lambda p: [p["items"][0].pop(k, None) for k in ("scored_by", "responds_to")]
        )
        self.assertIn("does not say who gave it", self.run_tool("validate", self.d, ok=1).stdout)
        self.assertEqual(offers()["priority"], 4800)
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(scored_by=OWNER))
        self.run_tool("validate", self.d, ok=0)
        self.assertEqual(offers()["priority"], 5760)
        # The weeks an item is taken to wait cannot be stretched past a quarter.
        self.edit("policy.json", lambda p: p.update(horizon_weeks=52))
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(urgency_per_week=100, team_judgment=0))
        self.assertEqual(offers()["priority"], 4800 + 100 * 13)

    def test_sustaining_includes_profit_and_debt_and_only_new_sales_are_walked_back(self):
        self.setup_business()

        def put(**econ):
            doc = json.dumps(self.position(**econ))
            self.run_tool("put", self.d, "position", "--by", OWNER, stdin=doc, ok=0)
            return self.pos()

        # Covering costs is not sustaining: lenders and the profit the business needs are counted.
        p = put(revenue_run_rate=560000, required_profit=40000, debt_service=20000)
        self.assertEqual((p["sustain_target"], p["mode"]), (580000, "sustain"))
        self.assertIn("does not yet cover", p["why"])
        # Revenue that repeats is not sold again, so the chain carries only the rest of the target.
        whole = put()["chain"][-1]["needed_per_month"]
        part = put(recurring_revenue=600000)["chain"][-1]["needed_per_month"]
        self.assertEqual(part, round(whole / 2, 1))  # the target is 1,200,000
        # An overdraft can be written down, and a market smaller than the revenue is questioned.
        self.assertEqual(put(cash=-15000)["revenue_run_rate"], 600000)
        small = self.position()
        small["market"]["serviceable"] = 1000
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(small), ok=0)
        self.assertIn("larger than the serviceable market", self.run_tool("watch", self.d, ok=0).stdout)

    def test_a_business_may_name_who_approves_each_governed_document(self):
        self.setup_business()
        self.run_tool("put", self.d, "position", "--by", SECOND, stdin=json.dumps(self.position()), ok=0)
        self.edit(os.path.join("roles", "role-map.json"), lambda m: m.update(approvers={"position": [OWNER]}))
        self.run_tool("validate", self.d, ok=0)
        refused = self.run_tool("sign", self.d, "position", "--by", SECOND, ok=1)
        self.assertIn(f"approved by {OWNER}", refused.stdout + refused.stderr)
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        self.run_tool("sign", self.d, "plan", "--by", SECOND, ok=0)  # no approver is named for the plan
        self.edit("PRIORITIES.json", lambda p: [i.update(lever="delivery") for i in p["items"]])
        # The person a rule binds cannot lift it: who approves is changed only by the decider.
        path = os.path.join(self.d, "roles", "role-map.json")
        with open(path) as f:
            role_map = json.load(f)
        role_map["approvers"] = {"position": [SECOND]}
        refused = self.run_tool("put", self.d, "role-map", "--by", SECOND, stdin=json.dumps(role_map), ok=1)
        self.assertIn(f"changed only by {OWNER}", refused.stdout + refused.stderr)
        # A rule may name one document or a kind of document, and the weekly review is covered too.
        role_map["approvers"] = {"role:leadership": [OWNER], "priorities": [OWNER]}
        self.run_tool("put", self.d, "role-map", "--by", OWNER, stdin=json.dumps(role_map), ok=0)
        self.run_tool("sign", self.d, "role:leadership", "--by", SECOND, ok=1)
        self.run_tool("sign", self.d, "priorities", "--by", SECOND, ok=1)
        self.run_tool("sign", self.d, "priorities", "--by", OWNER, ok=0)
        self.edit(os.path.join("roles", "role-map.json"), lambda m: m.update(approvers={"invoices": [OWNER]}))
        self.assertIn(
            "not a document that carries an approval", self.run_tool("validate", self.d, ok=1).stdout
        )
        self.edit(
            os.path.join("roles", "role-map.json"), lambda m: (m.pop("approvers"), m.update(approver={}))
        )
        self.assertIn("Check the spelling", self.run_tool("validate", self.d, ok=1).stdout)

    def test_a_forecast_is_closed_once_for_listed_work_by_someone_else(self):
        self.setup_business()
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(proposed_by=SECOND))

        def close(item, by, realized="100"):
            p = self.run_tool("close-forecast", self.d, "--item", item, "--realized", realized, "--by", by)
            return p.returncode, p.stdout + p.stderr

        self.assertIn("must be on the priority list", close("invented", OWNER)[1])
        self.assertIn("someone other than", close("offers", SECOND)[1])
        self.assertIn("finite number", close("offers", OWNER, "inf")[1])
        self.assertEqual(close("offers", OWNER)[0], 0)
        self.assertIn("already closed", close("offers", OWNER)[1])
        self.run_tool("rank", self.d, ok=0)

    def test_an_empty_portfolio_does_not_distort_the_shares_of_the_rest(self):
        self.setup_business()

        def item(n, serves, lane):
            return {
                "id": f"{serves}-{n}",
                "title": "Work",
                "lane": lane,
                "serves": serves,
                "compass_fit": 1,
                "contribution": 1000 - n,
                "capacity": 1,
            }

        items = [item(n, "lights-on", "keep-the-lights-on") for n in range(40)]
        items += [item(n, "w-offers", "grow-the-business") for n in range(40)]
        items += [item(n, "unplanned", "grow-the-business") for n in range(40)]
        self.edit("PRIORITIES.json", lambda p: p.update(items=items))  # nothing in research
        top = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"][:32]
        count = {name: sum(1 for i in top if i["portfolio"] == name) for name in ("run", "grow", "reserve")}
        self.assertEqual(count, {"run": 20, "grow": 10, "reserve": 2})  # 0.50 : 0.25 : 0.05
        # A share is a ceiling. A portfolio with little worth doing passes its turn, so filing a
        # one-dollar chore under another heading does not buy it a place above real work.
        chores = [dict(item(0, "lights-on", "keep-the-lights-on"), id="chore", contribution=1)]
        chores += [dict(item(0, "unplanned", "grow-the-business"), id="odd-job", contribution=10)]
        bids = [dict(item(n, "w-offers", "grow-the-business"), contribution=150000 - n) for n in range(4)]
        self.edit("PRIORITIES.json", lambda p: p.update(items=chores + bids))
        order = [i["id"] for i in json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]]
        self.assertEqual(set(order[-2:]), {"odd-job", "chore"})
        self.assertEqual(len(order), 6)
        # Cash is counted after what lenders are owed, so a firm that covers its costs and not its
        # debt is told how long its cash lasts.
        owing = self.position(revenue_run_rate=500000, cost_to_run=480000, debt_service=100000, cash=15000)
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(owing), ok=0)
        pos = json.loads(self.run_tool("position", self.d, "--json", ok=0).stdout)
        self.assertEqual((pos["mode"], pos["runway_months"]), ("survive", 2.2))
        owing["economics"].update(recurring_revenue=700000)
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(owing), ok=0)
        self.assertIn("larger than the revenue run rate", self.run_tool("validate", self.d, ok=1).stdout)

    def test_effort_goes_to_the_constraint_and_to_what_builds_advantage(self):
        self.setup_business()

        def scores():
            r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
            return {i["id"]: i for i in r["ranked"]}

        self.edit(
            "PRIORITIES.json",
            lambda p: [
                p["items"][0].update(
                    lever="sales", relieves_constraint=True, scored_by=OWNER, proposed_by=SECOND
                ),
                p["items"][1].update(lever="marketing", adds_volume=True),
                p["items"][2].update(lever="delivery"),
            ],
        )
        before = scores()
        plan = self.plan()
        plan["goals"][3]["builds"] = "case-library"
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(plan), ok=0)
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(self.position()), ok=0)
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        self.run_tool("validate", self.d, ok=0)
        after = scores()
        self.edit("POSITION.json", lambda p: p["approval"].update(approved_by=""))
        self.assertEqual(
            scores()["offers"]["priority"], before["offers"]["priority"]
        )  # an unapproved position weighs nothing
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        self.assertEqual(
            after["offers"]["priority"], round(before["offers"]["priority"] * 1.5, 2)
        )  # adds capacity at the constraint
        self.assertEqual(
            after["prototype"]["priority"], round(before["prototype"]["priority"] * 0.75 * 1.3, 2)
        )  # upstream of it, but builds a structural advantage
        self.assertIn("adds capacity at the constraint", after["offers"]["inputs"]["focus"]["from"])
        # Work that consumes the constraint says how much, and is then ranked by its yield per unit.
        # Leaving the figure out is refused, so silence cannot outrank an honest estimate.
        self.edit("PRIORITIES.json", lambda p: p["items"][0].pop("relieves_constraint"))
        self.assertIn("must state the units", self.run_tool("validate", self.d, ok=1).stdout)
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(constraint_units=3))
        self.run_tool("validate", self.d, ok=0)
        # Claiming to add capacity there is not free: it is on the constraint's lever, and a second person says so.
        self.edit(
            "PRIORITIES.json", lambda p: p["items"][2].update(lever="research", relieves_constraint=True)
        )
        out = self.run_tool("validate", self.d, ok=1).stdout
        self.assertIn("is not on its lever", out)
        self.assertIn("Someone other than its proposer must confirm", out)
        self.assertEqual(scores()["books"]["inputs"]["focus"]["value"], 1.0)
        self.edit(
            "PRIORITIES.json", lambda p: [p["items"][2].pop(k) for k in ("lever", "relieves_constraint")]
        )
        used = scores()["offers"]
        self.assertEqual(used["inputs"]["focus"]["value"], 1.0)
        # One item on the constraint has nothing to be compared with, so its value stands.
        self.assertEqual(used["priority"], before["offers"]["priority"])
        self.edit("PRIORITIES.json", lambda p: p["items"][1].update(constraint_units=1))
        self.assertIn("is not on its lever", self.run_tool("validate", self.d, ok=1).stdout)
        self.edit("PRIORITIES.json", lambda p: p["items"][1].pop("constraint_units"))
        # A position edited by hand after it was signed no longer weighs on the list.
        self.assertEqual(scores()["prototype"]["inputs"]["advantage"]["value"], 1.3)
        self.edit("POSITION.json", lambda p: p["market"].update(note="edited after signing"))
        self.assertEqual(scores()["prototype"]["inputs"]["advantage"]["value"], 1.0)
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        self.assertEqual(scores()["prototype"]["inputs"]["advantage"]["value"], 1.3)
        plan["goals"][3]["builds"] = "nothing-listed"
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(plan), ok=0)
        self.assertIn("which the position does not list", self.run_tool("validate", self.d, ok=1).stdout)

    def test_a_signature_binds_what_was_signed_and_research_keeps_its_turn(self):
        self.setup_business()

        def ranked():
            return json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]

        self.assertEqual({i["portfolio"] for i in ranked()}, {"run", "grow", "research"})
        # A plan edited by hand after it was approved stops weighing on the list, and says so.
        self.edit(
            "PLAN.json", lambda p: p["portfolios"].update(run=0.01, grow=0.01, research=0.97, reserve=0.01)
        )
        self.assertTrue(all("portfolio" not in i for i in ranked()))
        self.assertIn("PLAN.json was changed after", self.run_tool("validate", self.d, ok=1).stdout)
        refused = self.run_tool("sign", self.d, "priorities", "--by", OWNER, ok=1)
        self.assertIn("cannot be signed", refused.stderr)
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(self.plan()), ok=0)
        # The same holds for the Compass, and for the list once it has been reviewed.
        self.run_tool("sign", self.d, "priorities", "--by", OWNER, "--money", "1", "--trust", "1", ok=0)
        self.assertNotIn("changed since", self.run_tool("conformance", self.d).stdout)
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(contribution=9e9))
        self.assertIn("has changed since it was last reviewed", self.run_tool("conformance", self.d).stdout)
        self.edit("COMPASS.json", lambda c: c["approval"].update(approved_by=OWNER))  # typed in, never signed
        self.assertIn("COMPASS.json was changed after", self.run_tool("validate", self.d, ok=1).stdout)
        self.edit("COMPASS.json", lambda c: c["approval"].update(approved_by=""))
        # Research keeps its turn however small its figures; other portfolios pass theirs below a tenth.
        items = [dict(i) for i in self.record_free_items()]
        self.edit("PRIORITIES.json", lambda p: p.update(items=items))
        order = [i["id"] for i in ranked()]
        self.assertLess(order.index("lab-0"), 8)
        self.assertEqual(order[-1], "chore")
        # The fraction is bounded, and a figure that is not one is refused and never used.
        with open(os.path.join(self.d, "policy.json"), "w") as f:
            json.dump({"portfolio_pass_fraction": 5}, f)
        self.assertIn("policy.json", self.run_tool("validate", self.d, ok=1).stdout)
        self.assertEqual([i["id"] for i in ranked()][-1], "chore")

    def record_free_items(self):
        def item(name, serves, value):
            base = {"id": name, "title": name, "lane": "grow-the-business", "serves": serves}
            return {**base, "compass_fit": 1, "capacity": 1, "contribution": value}

        bids = [item(f"bid-{n}", "w-offers", 60000 - n) for n in range(12)]
        labs = [item(f"lab-{n}", "y-lab", 2500 - n) for n in range(3)]
        return bids + labs + [item("chore", "lights-on", 1)]

    def test_when_a_person_leaves_the_list_can_still_be_signed_honestly(self):
        self.setup_business()
        self.run_tool("people", self.d, "--name", "Cat Third", "--by", OWNER, ok=0)
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"][0].update(team_judgment=0.1, proposed_by=SECOND, scored_by=OWNER),
        )
        plan = self.plan()
        plan["goals"][3]["owner"] = SECOND
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(plan), ok=0)
        self.run_tool("sign", self.d, "priorities", "--by", OWNER, "--money", "1", "--trust", "1", ok=0)
        left = self.run_tool(
            "people", self.d, "--remove", SECOND, "--successor", "Cat Third", "--by", OWNER, ok=0
        )
        self.assertIn("waits for approval again", left.stdout)
        # The kit changed the plan, so it says so wherever the list is read, and a person approves it again.
        self.assertIn(
            "NOTE: the plan is not approved as it stands", self.run_tool("rank", self.d, ok=0).stdout
        )
        self.assertNotIn("changed after", self.run_tool("validate", self.d).stdout)
        self.run_tool("sign", self.d, "plan", "--by", OWNER, ok=0)
        # The person who left is still the proposer of what they proposed, and the judgment on it stands.
        self.run_tool("validate", self.d, ok=0)
        ranked = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]
        self.assertEqual(next(i for i in ranked if i["id"] == "offers")["priority"], 9900.0)
        self.run_tool("sign", self.d, "priorities", "--by", OWNER, "--money", "1", "--trust", "1", ok=0)

    def test_work_on_the_constraint_is_ranked_by_yield_whatever_the_unit(self):
        self.setup_business()
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(self.position()), ok=0)
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)  # proposals bind, on the sales lever

        def item(name, value, units, lever="sales", **more):
            base = {"id": name, "title": name, "lane": "grow-the-business", "serves": "unplanned"}
            base.update(compass_fit=1, capacity=1, contribution=value, lever=lever, constraint_units=units)
            return {**base, **more}

        def priorities(scale, extra=(), **more):
            two = {"proposed_by": OWNER, "scored_by": SECOND}
            items = [item("a", 9000, 3 * scale, **two), item("b", 9000, 1 * scale, **two)]
            items += [item("c", 6000, 2 * scale, **{**two, **more}), item("d", 5000, None, lever="delivery")]
            self.edit("PRIORITIES.json", lambda p: p.update(items=items + list(extra)))
            ranked = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]
            return {i["id"]: i["priority"] for i in ranked}

        days = priorities(1)  # yields 3,000, 9,000 and 3,000 a unit: the median is 3,000
        self.assertEqual(days, {"a": 9000.0, "b": 11970.0, "c": 6000.0, "d": 5000.0})
        self.run_tool("validate", self.d, ok=0)
        self.assertEqual(priorities(8), days)  # the same work counted in hours
        self.assertEqual(priorities(0.001), days)
        # Work that will not be ranked does not set the scale.
        two = {"proposed_by": OWNER, "scored_by": SECOND}
        decoys = [item(f"decoy-{n}", 1, 1000, compass_fit=0, **two) for n in range(3)]
        self.assertEqual(priorities(1, extra=decoys + [item("loss", -9e9, 1, **two)]), days)
        # Units the proposer states alone are not used, and with fewer than three to compare nothing is scaled.
        self.assertEqual(priorities(1, scored_by=OWNER), {"a": 9000.0, "b": 9000.0, "c": 6000.0, "d": 5000.0})
        # The best use of the constraint earns a third more at most, whatever is claimed.
        self.assertEqual(priorities(1, constraint_units=0.0001)["c"], 7980.0)
        # Work for a goal that was dropped will be parked, so it neither sets the scale nor makes two count as three.
        plan = self.plan()
        plan["goals"][3]["status"] = "dropped"
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(plan), ok=0)
        gone = item("gone", 1, 1000, serves=plan["goals"][3]["id"], proposed_by=OWNER, scored_by=SECOND)
        two = {"proposed_by": OWNER, "scored_by": SECOND}
        pair = [item("a", 9000, 3, **two), item("b", 9000, 6, **two), gone]
        self.edit("PRIORITIES.json", lambda p: p.update(items=pair))
        ranked = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]
        self.assertEqual({i["id"]: i["priority"] for i in ranked}, {"a": 9000.0, "b": 9000.0})
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(self.plan()), ok=0)
        # With no constraint approved, stated units change nothing.
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(self.position()), ok=0)
        self.assertEqual(priorities(1)["b"], 9000.0)

    def test_market_signals_move_the_list_and_each_lever_shows_its_return(self):
        self.setup_business()
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(self.position()), ok=0)
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        self.run_tool(
            "put",
            self.d,
            "signals",
            "--by",
            OWNER,
            stdin=json.dumps(
                {
                    "signals": [
                        {
                            "id": "rival-price",
                            "kind": "competition",
                            "source": "monthly price check",
                            "moves": "environment",
                            "factor": 1.4,
                            "band": {"low": 0.9},
                        }
                    ]
                }
            ),
            ok=0,
        )
        self.edit(
            "PRIORITIES.json",
            lambda p: [
                p["items"][0].update(
                    responds_to=["rival-price"], lever="sales", proposed_by=SECOND, scored_by=OWNER
                ),
                p["items"][1].update(lever="marketing"),
            ],
        )
        r = lambda: next(
            i
            for i in json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]
            if i["id"] == "offers"
        )
        base = r()["priority"]
        self.run_tool("signal", self.d, "read", "--id", "rival-price", "--value", "0.8", "--by", OWNER, ok=0)
        self.assertEqual(r()["priority"], round(base * 1.4, 2))
        self.log("effort", "--item", "offers", "--hours", "10")
        self.log("outcome", "--item", "offers", "--contribution", "2400")
        self.log("effort", "--item", "prototype", "--hours", "5")
        lv = self.pos()["levers"]
        self.assertEqual((lv["sales"]["cost"], lv["sales"]["return"]), (800.0, 3.0))
        self.assertIn(
            "LEVER marketing: cost 400.00 and brought back 0.00", self.run_tool("watch", self.d, ok=0).stdout
        )

    def test_each_dimension_moves_with_its_own_source_and_no_other(self):
        self.setup_business()
        plan = self.plan()
        plan["goals"][0]["builds"] = "case-library"
        self.run_tool("put", self.d, "plan", "--by", OWNER, stdin=json.dumps(plan), ok=0)
        self.run_tool("put", self.d, "position", "--by", OWNER, stdin=json.dumps(self.position()), ok=0)
        self.run_tool("sign", self.d, "position", "--by", OWNER, ok=0)
        self.run_tool(
            "put",
            self.d,
            "signals",
            "--by",
            OWNER,
            stdin=json.dumps(
                {
                    "signals": [
                        {
                            "id": "asks",
                            "kind": "voice",
                            "source": "calls",
                            "moves": "customer_voice",
                            "band": {"high": 2},
                        },
                        {
                            "id": "rival",
                            "kind": "competition",
                            "source": "price check",
                            "moves": "environment",
                            "band": {"low": 0.9},
                        },
                    ]
                }
            ),
            ok=0,
        )
        self.edit(
            "PRIORITIES.json",
            lambda p: p["items"][0].update(
                responds_to=["asks", "rival"],
                lever="sales",
                relieves_constraint=True,
                scored_by=OWNER,
                owner=OWNER,
                proposed_by=SECOND,
            ),
        )

        def inputs():
            r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
            return {
                k: v["value"]
                for k, v in next(i for i in r["ranked"] if i["id"] == "offers")["inputs"].items()
            }

        base = inputs()
        self.assertEqual(
            base,
            {
                "customer_voice": 1.0,
                "market_force": 1.0,
                "advantage": 1.3,
                "focus": 1.5,
                "entropy_tax": 0.0,
                "calibration": 1.0,
            },
        )

        def only(changed, now):
            self.assertEqual({k for k in base if now[k] != base[k]}, {changed})

        self.run_tool("signal", self.d, "read", "--id", "asks", "--value", "5", "--by", OWNER, ok=0)
        only("customer_voice", inputs())
        self.run_tool("signal", self.d, "read", "--id", "asks", "--value", "1", "--by", OWNER, ok=0)
        self.run_tool("signal", self.d, "read", "--id", "rival", "--value", "0.5", "--by", OWNER, ok=0)
        only("market_force", inputs())
        self.run_tool("signal", self.d, "read", "--id", "rival", "--value", "1", "--by", OWNER, ok=0)
        self.close_forecasts("old", 100, 50, n=10)
        self.assertEqual(inputs(), base)  # how forecasts turned out is reported and moves nothing
        # An item that already divides its value by the constraint is not credited for the constraint a second time.
        self.edit("PRIORITIES.json", lambda p: p["items"][0].update(constraint_units=2))
        self.assertEqual(inputs()["focus"], 1.0)

    def test_a_pivot_is_drift_chosen_on_purpose(self):
        self.setup_business()
        self.log("effort", "--item", "prototype", "--hours", "18")
        self.tick()
        self.log("effort", "--item", "offers", "--hours", "2")
        self.assertIn("DRIFT y-lab", self.run_tool("watch", self.d, ok=0).stdout)
        self.assertNotEqual(
            self.run_tool(
                "checkpoint",
                self.d,
                "--goal",
                "y-retainers",
                "--decision",
                "pivot",
                "--by",
                OWNER,
                "--reason",
                "x",
            ).returncode,
            0,
        )
        out = self.run_tool(
            "checkpoint",
            self.d,
            "--goal",
            "y-retainers",
            "--decision",
            "pivot",
            "--to",
            "y-lab",
            "--by",
            OWNER,
            "--reason",
            "Review packs sell to a market we can reach; retainers do not",
            ok=0,
        ).stdout
        self.assertIn("pivot from y-retainers to y-lab", out)
        watch = self.run_tool("watch", self.d, ok=0).stdout
        self.assertNotIn("DRIFT y-lab", watch)
        self.assertNotIn("DRIFT y-retainers", watch)
        # The pivot changed the plan, so it weighs on the list again once a person has approved it.
        r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
        self.assertEqual(r["parked"], [])
        self.run_tool("sign", self.d, "plan", "--by", OWNER, ok=0)
        r = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)
        self.assertEqual([i["id"] for i in r["parked"]], ["offers"])  # work for the goal that was left
        self.assertIn("Pivot from", self.run_tool("lessons", self.d, "list", ok=0).stdout)
        with open(os.path.join(self.d, "PLAN.json")) as f:
            plan = json.load(f)
        self.assertEqual((plan["goals"][3]["intended_share"], plan["approval"]["approved_by"]), (1.0, OWNER))

    def test_voice_and_personas_are_a_governed_document(self):
        self.setup_business()
        voice = {
            "personas": [
                {
                    "id": "owner-operator",
                    "who": "Runs a trades firm of 3 to 20 people",
                    "needs": ["books done monthly"],
                }
            ],
            "voice": {"is": ["plain", "exact"], "is_not": ["salesy"], "never_say": ["guaranteed savings"]},
            "claims": [
                {"claim": "Month end closed in five working days", "support": "Our last twelve closes"}
            ],
            "approval": {"approved_by": "x", "approved_on": "x"},
        }
        bare = dict(voice, claims=[{"claim": "Best in the province", "support": ""}])
        self.assertNotEqual(
            self.run_tool("put", self.d, "voice", "--by", OWNER, stdin=json.dumps(bare)).returncode, 0
        )  # a claim names its support
        self.assertNotEqual(
            self.run_tool("put", self.d, "voice", "--by", SEAT, stdin=json.dumps(voice)).returncode, 0
        )
        self.run_tool("put", self.d, "voice", "--by", OWNER, stdin=json.dumps(voice), ok=0)
        with open(os.path.join(self.d, "VOICE.json")) as f:
            self.assertEqual(json.load(f)["approval"]["approved_by"], "")  # a change clears the approval
        self.run_tool("sign", self.d, "voice", "--by", OWNER, ok=0)
        self.run_tool("validate", self.d, ok=0)


class Extending(Base):
    """A layer is one file dropped into kit/layers/. The core is not edited."""

    def test_a_dropped_in_layer_adds_a_command_a_check_a_flag_and_a_dimension(self):
        import shutil
        import subprocess

        kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        copy = os.path.join(self.tmp, "kit")
        shutil.copytree(kit, copy, ignore=shutil.ignore_patterns("__pycache__", "tests"))
        with open(os.path.join(copy, "layers", "season.py"), "w") as f:
            f.write('''"""Season: an example layer."""
def register(core, cmd):
    cmd("season", lambda a: print("peak"), "say the season")
def validate(core, d, errs):
    if any(i.get("season") == "never" for i in core.load(d + "/PRIORITIES.json")["items"]):
        errs.append("SEASON: an item is marked for a season that does not exist")
def watch(core, d):
    return ["SEASON: peak season starts in two weeks"]
def score(core, d, item):
    m = 2.0 if item.get("season") == "peak" else 1.0
    return m, {"season": {"value": m, "from": "the item's season"}}
''')
        tool = os.path.join(copy, "bdlc.py")

        def run(*args):
            env = dict(os.environ, BDLC_NOW=self.clock.isoformat())
            return subprocess.run([sys.executable, tool, *args], capture_output=True, text=True, env=env)

        self.init()
        self.edit(
            "PRIORITIES.json",
            lambda p: p.update(
                mode="calculated",
                items=[
                    {
                        "id": "a",
                        "title": "A",
                        "lane": "grow-the-business",
                        "compass_fit": 1,
                        "contribution": 100,
                        "capacity": 1,
                        "season": "peak",
                    },
                    {
                        "id": "b",
                        "title": "B",
                        "lane": "grow-the-business",
                        "compass_fit": 1,
                        "contribution": 150,
                        "capacity": 1,
                    },
                ],
            ),
        )
        self.assertIn("season", run("layers", self.d).stdout)
        # Before the folder declares the module, the two kits rank alike: loaded is not applied.
        plain = json.loads(self.run_tool("rank", self.d, "--json", ok=0).stdout)["ranked"]
        self.assertEqual([i["id"] for i in plain], ["b", "a"])
        self.assertEqual(
            [i["id"] for i in json.loads(run("rank", self.d, "--json").stdout)["ranked"]], ["b", "a"]
        )
        self.assertEqual(run("modules", self.d, "--declare", "season", "--by", OWNER).returncode, 0)
        self.assertEqual(run("season", self.d).stdout.strip(), "peak")
        self.assertIn("SEASON: peak season starts", run("watch", self.d).stdout)
        ranked = json.loads(run("rank", self.d, "--json").stdout)["ranked"]
        self.assertEqual([(i["id"], i["priority"]) for i in ranked], [("a", 200.0), ("b", 150.0)])
        self.assertEqual(ranked[0]["inputs"]["season"]["from"], "the item's season")
        # The unmodified kit, without the file, now refuses the folder and names the module.
        self.assertIn("season", self.run_tool("rank", self.d, "--json", ok=1).stderr)
        self.edit("PRIORITIES.json", lambda p: p["items"][1].update(season="never"))
        self.assertIn("SEASON: an item is marked", run("validate", self.d).stdout)

    def test_a_folder_states_its_specification_and_can_be_brought_forward(self):
        self.init()
        with open(os.path.join(self.d, "bdlc.json")) as f:
            self.assertEqual(json.load(f)["specification"], "0.7")
        os.remove(os.path.join(self.d, "bdlc.json"))  # a folder from before the marker existed
        self.assertNotEqual(self.run_tool("migrate", self.d, "--by", SEAT).returncode, 0)
        self.assertIn(
            "now at specification 0.7", self.run_tool("migrate", self.d, "--by", OWNER, ok=0).stdout
        )
        self.edit("bdlc.json", lambda m: m.update(specification="9.0"))
        self.assertIn("newer than this kit", self.run_tool("validate", self.d, ok=1).stdout)

    def test_the_core_is_modules_that_import_one_way_and_keeps_the_names_layers_call(self):
        import ast
        import glob

        kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sys.path.insert(0, kit)
        import core

        stable = (
            "load save validate_file append read_record pending open_asks person people seats seat_path "
            "policy DEFAULT_POLICY now ts clean fail"
        )
        for name in stable.split():
            self.assertTrue(hasattr(core, name), f"a layer may call core.{name}, and it is gone")
        graph = {}
        for path in glob.glob(os.path.join(kit, "core", "*.py")):
            mod = os.path.basename(path)[:-3]
            if mod in ("__init__", "cli"):
                continue
            with open(path) as f:
                tree = ast.parse(f.read())
            graph[mod] = {n.module for n in tree.body if isinstance(n, ast.ImportFrom) and n.level == 1}
            self.assertLess(
                len(tree.body) and tree.body[-1].end_lineno, 700, f"core/{mod}.py has grown too long"
            )
        for mod in graph:  # a module and a function never share a name, or one would hide the other
            self.assertTrue(
                type(getattr(core, mod)).__name__ == "module", f"core.{mod} is hidden by a function"
            )
        done = set()
        while graph:  # peel off modules whose imports are all placed; a cycle leaves some that never are
            ready = [m for m, deps in graph.items() if deps <= done]
            self.assertTrue(ready, f"the core's modules import in a circle: {sorted(graph)}")
            done.update(ready)
            for m in ready:
                del graph[m]

    def test_the_record_holds_only_declared_kinds_of_entry_and_the_dictionary_lists_them(self):
        self.init()
        import re

        kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        written = set()
        import glob

        for f in glob.glob(os.path.join(kit, "core", "*.py")) + [os.path.join(kit, "layers", "direction.py")]:
            with open(f) as fh:
                src = fh.read()
                written |= set(re.findall(r'append\(d, "([a-z_]+)"', src)) | set(
                    re.findall(r'append\(d, "[a-z_]+" if [^,]+ else "([a-z_]+)"', src)
                )
        data = json.loads(self.run_tool("data", self.d, "--json", ok=0).stdout)
        self.assertEqual(
            written - set(data["record"]["types"]), set()
        )  # nothing is written that is not declared
        kinds = {k["kind"]: k for k in data["kinds"]}
        for k in (
            "Goal",
            "Position",
            "Advantage",
            "Market",
            "Persona",
            "Competitor",
            "Experiment",
            "Supplier",
            "Obligation",
            "Lever",
        ):
            self.assertIn(k, kinds)
        self.assertTrue(kinds["Client"]["personal_data"] and not kinds["Goal"]["personal_data"])
        for k in kinds.values():  # every relation points at a kind that exists
            for target in k["relates"].values():
                self.assertIn(target, kinds, f"{k['kind']} relates to an unknown kind {target}")
        self.assertIn("plan", data["files"])
        self.assertNotEqual(
            self.run_tool(
                "log",
                self.d,
                "effort",
                "--seat",
                SEAT,
                "--category",
                CAT,
                "--by",
                OWNER,
                "--item",
                "not-on-the-list",
                "--hours",
                "2",
            ).returncode,
            0,
        )

    def test_the_ontology_grows_by_proposal_and_a_stale_proposal_is_flagged(self):
        self.init()
        self.run_tool(
            "ontology", self.d, "propose", "--kind", "ServicePlan", "--by", SEAT, ok=0
        )  # a seat may notice something new
        self.assertNotEqual(
            self.run_tool("ontology", self.d, "approve", "--kind", "ServicePlan", "--by", SEAT).returncode, 0
        )
        self.assertNotIn("ONTOLOGY", self.run_tool("watch", self.d, ok=0).stdout)
        self.tick(days=20)
        self.assertIn(
            "ONTOLOGY: the kind 'ServicePlan' was proposed 20 days ago",
            self.run_tool("watch", self.d, ok=0).stdout,
        )
        self.run_tool("ontology", self.d, "approve", "--kind", "ServicePlan", "--by", OWNER, ok=0)
        self.assertNotIn("ONTOLOGY", self.run_tool("watch", self.d, ok=0).stdout)

    def test_an_operator_can_load_a_layer_kept_outside_the_kit(self):
        import subprocess

        priv = os.path.join(self.tmp, "private-layers")
        os.makedirs(priv)
        with open(os.path.join(priv, "outside.py"), "w") as f:
            f.write(
                '"""Outside: kept apart from the kit."""\ndef watch(core, d):\n    return ["OUTSIDE: loaded"]\n'
            )
        self.init()
        env = dict(os.environ, BDLC_NOW=self.clock.isoformat(), BDLC_LAYERS=priv)
        tool = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bdlc.py")

        def run(*args):
            return subprocess.run([sys.executable, tool, *args], capture_output=True, text=True, env=env)

        # Loaded and not declared: the folder's people never put it under this module, so it adds nothing.
        self.assertNotIn("OUTSIDE", run("watch", self.d).stdout)
        self.assertEqual(run("modules", self.d, "--declare", "outside", "--by", OWNER).returncode, 0)
        self.assertIn("OUTSIDE: loaded", run("watch", self.d).stdout)
        # A kit without the module now refuses the folder, and names what it lacks.
        self.assertIn("outside", self.run_tool("watch", self.d, ok=1).stderr)
