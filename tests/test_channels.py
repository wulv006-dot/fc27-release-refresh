"""Decision checks using only the fictional offline examples."""

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "fc27-release-refresh"
sys.path.insert(0, str(ROOT / "scripts"))

import channels
import review

DEMO = ROOT / "examples" / "demo.json"
PRIOR = ROOT / "examples" / "previous.json"
SIGNALS = ROOT / "examples" / "signals.json"


class TeamTests(unittest.TestCase):
    def setUp(self):
        self.current = review.read_snapshot(DEMO)
        self.signals = review.read_snapshot(SIGNALS)
        self.prior = review.read_snapshot(PRIOR)

    def item(self, key, source=None):
        data = source if source is not None else self.signals
        return next(r for r in data["items"] if r["platform"] == "north" and r["id"] == key)

    def board(self, **kwargs):
        return channels.plan(self.current, self.signals, self.prior, **kwargs)["platforms"]["north"]

    def task(self, key, team="ads", **kwargs):
        matches = [r for r in self.board(**kwargs)[team] if r["id"] == key]
        self.assertEqual(len(matches), 1)
        return matches[0]

    def test_free_guide_and_tradeable_edition_are_distinct(self):
        self.assertEqual(self.task("spark-reward", "seo")["action"], "guide_only")
        self.assertEqual(self.task("spark-reward")["group"], "hold")
        trade = self.task("spark-trade")
        self.assertEqual(trade["action"], "review_loss")
        self.assertEqual(trade["net_after_ads"], "-28.60")
        self.assertIsNone(trade["votes"])
        self.assertEqual(self.task("spark-trade", "seo")["usage_pct"], 1)

    def test_channel_specific_order_and_evidence(self):
        result = self.board()
        self.assertTrue(result["ads"][0]["alerts"])
        winners = [r for r in result["ads"] if r["group"] == "focus"]
        self.assertEqual(winners[0]["id"], "cedar-flex")
        self.assertEqual(winners[0]["net_after_ads"], "28.30")
        self.assertEqual(self.task("cedar-flex", "seo")["action"], "refresh_page")
        self.assertEqual(self.task("brook-left", "seo")["action"], "plan_page")
        self.assertEqual(self.task("brook-left")["group"], "test")
        self.assertNotIn("spend", self.task("cedar-flex", "seo"))
        self.assertNotIn("impressions", self.task("cedar-flex"))
        self.assertNotIn("cost", self.task("cedar-flex"))
        self.assertEqual(self.task("dune-right")["group"], "research")

    def test_sbc_and_upgrade_share_one_destination(self):
        self.assertEqual(self.task("spark-set", "seo")["action"], "guide_only")
        self.assertEqual(self.task("spark-set", "seo", seo_hours=80)["action"], "update_hub")
        self.assertEqual(self.task("spark-set")["group"], "focus")
        for team in ("seo", "ads"):
            row = self.task("spark-plus", team)
            self.assertEqual(row["parent"], "spark-set")
            self.assertEqual(row["action"], "attach_to_parent")
            self.assertEqual(row["buyers"], 4)
        self.assertEqual(self.task("spark-set")["buyers"], 15)

    def test_expiry_and_short_runway_apply_to_all_dependencies(self):
        for team in ("seo", "ads"):
            self.assertEqual(self.task("sunrise", team)["action"], "review_expiry")
        self.item("spark-set", self.current)["ends_at"] = "2032-03-08T12:00:00Z"
        self.item("cedar-flex", self.current)["ends_at"] = "2032-03-08T14:00:00+02:00"
        for key in ("spark-set", "spark-plus", "trio", "cedar-flex"):
            row = self.task(key)
            self.assertEqual(row["review_by"], "2032-03-08T12:00:00+00:00")
            self.assertEqual(row["action"], "review_expiry")
        self.assertEqual(self.task("trio", ads_hours=23)["group"], "test")
        self.assertEqual(self.task("trio", "seo", seo_hours=23)["action"], "plan_page")

    def test_basket_lift_is_not_profit(self):
        self.assertEqual(self.task("trio")["action"], "test_exact")
        self.assertEqual(self.task("bridge")["action"], "check_increment")
        self.assertEqual(self.task("bridge", "seo")["action"], "check_increment")
        self.assertEqual(self.task("crossing")["group"], "hold")

    def test_no_signals_is_a_research_list(self):
        boards = channels.plan(self.current)["platforms"]
        for team in ("ads", "seo"):
            self.assertTrue(all(r["group"] not in ("focus", "test") for r in boards["north"][team]))
        self.assertEqual(boards["south"]["ads"][0]["buyers"], 7)
        self.assertEqual(self.task("crest")["action"], "wait_for_attribution")
        self.assertEqual(self.task("crest")["change"], "reissued")
        for team in ("seo", "ads"):
            row = self.task("fog", team)
            self.assertEqual(row["action"], "verify_missing")
            self.assertIsNone(row["buyers"])

    def test_fresh_evidence_only_and_one_task_per_platform_and_team(self):
        a = channels.plan(self.current, self.signals, self.prior)
        self.current["items"].reverse()
        self.signals["items"].reverse()
        self.assertEqual(a, channels.plan(self.current, self.signals, self.prior))
        for team in ("seo", "ads"):
            self.assertEqual(a["platforms"]["south"][team][0]["group"], "research")
            self.assertEqual(len({r["id"] for r in self.board()[team]}), 14)
        self.assertEqual(set(self.board(team="seo")), {"seo"})

    def test_no_paid_result_without_cost_or_maturity(self):
        evidence = self.item("cedar-flex")["ads"]
        del evidence["contribution"]
        self.assertIsNone(self.task("cedar-flex")["net_after_ads"])
        self.assertEqual(self.task("cedar-flex")["group"], "research")
        evidence.update(contribution="14.00", mature=False)
        self.assertEqual(self.task("cedar-flex")["action"], "wait_for_attribution")
        evidence.update(mature=True, orders=1, contribution="60")
        self.assertNotEqual(self.task("cedar-flex")["group"], "focus")
        evidence.update(orders=9, landing="wrong")
        self.assertEqual(self.task("cedar-flex")["action"], "check_landing")

    def test_shared_topic_does_not_spawn_duplicate_pages(self):
        self.item("trio")["seo"]["topic"] = "left-role"
        for key in ("brook-left", "trio"):
            self.assertEqual(self.task(key, "seo")["action"], "map_topic")
        self.assertEqual(self.task("trio")["action"], "test_exact")

    def test_reject_mismatched_or_unsupported_signal(self):
        for patch in ({"unit": "tokens"}, {"as_of": self.prior["as_of"]}, {"window_hours": 49},
                      {"version": True}, {"unknown": "hidden"}, {"items": [None]}):
            with self.subTest(field=list(patch)), self.assertRaises(review.Invalid):
                channels.plan(self.current, {**self.signals, **patch})
        for key, patch in (("trio", {"members": ["brook-left", "cedar-flex"]}),
                           ("crest", {"round": "first"}), ("spark-plus", {"parent": "missing"}),
                           ("cedar-flex", {"person": "brook"}), ("cedar-flex", {"votes": False}),
                           ("cedar-flex", {"id": "not-found"}), ("cedar-flex", {"seo": {"topic": "=s"}}),
                           ("cedar-flex", {"seo": {"clicks": 3, "impressions": 2}}),
                           ("cedar-flex", {"ads": {"spend": "NaN"}}),
                           ("cedar-flex", {"ads": {"mature": 1}}),
                           ("cedar-flex", {"ads": {"landing": []}})):
            obj = deepcopy(self.signals)
            self.item(key, obj).update(patch)
            with self.subTest(key=key, fields=list(patch)), self.assertRaises(review.Invalid):
                channels.plan(self.current, obj)
        self.signals["items"].append(self.signals["items"][0])
        with self.assertRaises(review.Invalid):
            self.board()

    def test_scouting_without_sales_orders_or_costs(self):
        for item in self.current["items"]:
            for k in ("buyers", "visitors", "cost"):
                item.pop(k, None)
        for metric in self.signals["items"]:
            metric.pop("ads", None)
            metric.pop("seo", None)
        self.assertEqual(self.task("spark-set", "seo")["action"], "map_intent")
        self.assertEqual(self.task("spark-set")["action"], "verify_landing")
        self.assertEqual(self.task("trio")["group"], "research")
        self.assertEqual(self.task("trio")["members"], ["cedar-flex", "brook-left", "spark-trade"])
        self.assertEqual(self.task("trio", "seo")["saving"], "6.40")
        self.assertEqual(self.task("spark-reward")["group"], "hold")
        self.assertEqual(self.task("crossing", "seo")["group"], "hold")
        for team in ("ads", "seo"):
            self.assertFalse({r["group"] for r in self.board()[team]} & {"test", "focus"})

    def test_edition_safe_ranking_and_withdrawn_members(self):
        self.item("brook-left")["available"] = False
        for team in ("seo", "ads"):
            for key in ("trio", "brook-left", "bridge"):
                r = self.task(key, team)
                self.assertEqual(r["group"], "hold")
                self.assertIn("unavailable", r["checks"])
        self.item("spark-set")["available"] = False
        self.assertEqual(self.task("spark-plus")["group"], "hold")
        self.assertEqual(self.task("cedar-flex")["group"], "focus")
        self.assertEqual(self.task("cedar-flex")["rank_in_kind"], 1)
        self.assertEqual(self.task("brook-left")["rank_in_kind"], 1)
        self.assertNotIn("unavailable", self.task("spark-trade")["checks"])

    def test_no_double_counted_search_opportunity(self):
        self.item("spark-plus")["seo"]["topic"] = "flex-starter"
        self.assertEqual(self.task("cedar-flex", "seo")["action"], "refresh_page")
        self.item("brook-left")["seo"]["topic"] = "flex-starter"
        self.assertEqual(self.task("cedar-flex", "seo")["action"], "map_topic")
        self.assertEqual(self.task("brook-left", "seo")["action"], "map_topic")
        self.assertEqual(self.task("cedar-flex")["group"], "focus")

    def test_no_test_if_paid_traffic_has_missing_spend(self):
        self.item("brook-left")["ads"].update(clicks=2, orders=1)
        self.assertEqual(self.task("brook-left")["action"], "check_spend")
        self.item("brook-left")["ads"].update(spend="5.10", contribution="-2.00", mature=True)
        self.assertEqual(self.task("brook-left")["net_after_ads"], "-7.10")
        self.assertEqual(self.task("brook-left")["action"], "review_loss")

    def test_commercial_focus_requires_current_offer_and_search_evidence(self):
        self.item("cedar-flex")["seo"].update(impressions=0, clicks=0)
        self.assertEqual(self.task("cedar-flex", "seo")["action"], "verify_search_demand")
        self.item("cedar-flex", self.current)["ends_at"] = self.current["as_of"]
        for team in ("seo", "ads"):
            self.assertEqual(self.task("trio", team)["action"], "review_expiry")
            self.assertEqual(self.task("bridge", team)["action"], "review_expiry")

    def test_negative_runways_and_malformed_availability(self):
        for arg in ({"team": "all"}, {"seo_hours": -1}, {"ads_hours": True}):
            with self.assertRaises(review.Invalid):
                self.board(**arg)
        self.item("trio")["available"] = 1
        with self.assertRaises(review.Invalid):
            self.board()

    def test_corrections_survive_offer_holds_and_increment_checks(self):
        for key in ("bridge", "ivy-new"):
            signal = self.item(key)
            signal["seo"] = {"page": "wrong"}
            signal["ads"] = dict(landing="wrong", clicks=5, orders=0, spend="20",
                                 contribution="0", mature=True)
            row = self.task(key)
            self.assertIn("check_landing", row["alerts"])
            self.assertIn("review_loss", row["alerts"])
            self.assertEqual(self.task(key, "seo")["alerts"], ["check_destination"])
            self.assertNotIn(row["group"], ("test", "focus"))
        self.assertEqual(self.task("ivy-new")["group"], "hold")
        self.assertEqual(self.task("bridge", "seo")["action"], "check_destination")
        self.item("bridge")["ads"]["landing"] = "ready"
        self.assertEqual(self.task("bridge")["action"], "review_loss")
        self.assertIn("check_incremental_value", self.task("bridge")["checks"])
        self.item("bridge")["ads"]["mature"] = False
        self.assertNotIn("review_loss", self.task("bridge")["alerts"])

    def test_all_urgent_checks_even_when_expired(self):
        self.item("sunrise")["ads"].update(landing="missing", contribution="0")
        self.assertEqual(self.task("sunrise")["alerts"],
                         ["review_expiry", "check_landing", "review_loss"])
        self.assertEqual(self.task("sunrise")["action"], "review_expiry")
        self.assertEqual(self.task("spark-trade", "seo")["alerts"], [])
        self.assertEqual(self.task("spark-set")["alerts"], [])

    def test_usage_can_prioritize_scouting_only_with_comparable_paid_peers(self):
        # A high-usage cheap card and a free reward cannot stand in for the paid edition.
        hero = self.item("cedar-flex", self.current)
        hero["usage_pct"] = 15
        hero["roles"] = ["left", "middle"]
        self.item("brook-left", self.current).update(usage_pct=40)
        self.item("spark-reward", self.current).update(roles=["left"], usage_pct=96)
        self.item("spark-trade", self.current).update(roles=["left"], usage_pct=1, price="18")
        for item in self.current["items"]:
            for key in ("cost", "visitors", "buyers"):
                item.pop(key, None)
        boards = channels.plan(self.current)["platforms"]
        for name in ("seo", "ads"):
            scouting = [r for r in boards["north"][name]
                        if r["group"] == "research" and r["kind"] == "player"]
            self.assertEqual(scouting[0]["id"], "cedar-flex")
            self.assertEqual(scouting[0]["usage_roles"], ["left"])
            self.assertEqual(scouting[0]["rank_in_kind"], 1)
            self.assertTrue(all(r["usage_roles"] == [] for r in scouting[1:]))
            self.assertEqual(boards["south"][name][0]["usage_roles"], [])
        self.item("brook-left")["available"] = False
        self.assertEqual(self.task("cedar-flex")["usage_roles"], [])

    def test_unobserved_usage_and_below_median_usage_have_no_priority(self):
        self.item("spark-trade", self.current).update(roles=["left"], usage_pct=20, price="18")
        self.assertEqual(self.task("cedar-flex")["usage_roles"], [])
        self.item("spark-trade", self.current)["usage_pct"] = None
        self.assertEqual(self.task("cedar-flex")["usage_roles"], [])

    @staticmethod
    def cli(*args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "channels.py"), DEMO, *args],
                              capture_output=True, text=True, check=False)

    def test_csv_contains_only_requested_team_and_all_platforms(self):
        p = self.cli("--signals", SIGNALS, "--team", "seo", "--format", "csv", "--previous", PRIOR)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = list(csv.DictReader(p.stdout.splitlines()))
        self.assertEqual(len(rows), 15)
        self.assertEqual({r["team"] for r in rows}, {"seo"})
        self.assertEqual({r["platform"] for r in rows}, {"north", "south"})
        self.assertNotIn("spend", rows[0])
        self.assertNotIn("cost", rows[0])
        self.assertEqual(json.loads(self.cli().stdout), channels.plan(self.current))

    def test_bad_signal_never_prints_a_value_or_partial_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "signals.json"
            for raw in ('{"hidden":"do-not-print","hidden":0}', '{"hidden":"do-not-print"}', 'null'):
                path.write_text(raw, encoding="utf-8")
                p = self.cli("--signals", path)
                self.assertEqual(p.returncode, 2)
                self.assertFalse(p.stdout)
                self.assertNotIn("do-not-print", p.stderr)
                self.assertNotIn("Traceback", p.stderr)


if __name__ == "__main__":
    unittest.main()
