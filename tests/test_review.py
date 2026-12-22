"""Behavioral checks using the public, fictional fixtures."""

import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "fc27-release-refresh"
sys.path.insert(0, str(ROOT / "scripts"))

import review  # noqa: E402

DEMO = ROOT / "examples" / "demo.json"
PREVIOUS = ROOT / "examples" / "previous.json"


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.data = review.read_snapshot(DEMO)
        self.old = review.read_snapshot(PREVIOUS)

    def item(self, key, platform="north"):
        return next(r for r in self.data["items"] if r["platform"] == platform and r["id"] == key)

    def board(self):
        return review.review(self.data)["platforms"]["north"]

    def details(self, key):
        return self.board()["details"][key]

    def test_demo_and_platform_scope(self):
        boards = review.review(self.data)["platforms"]
        self.assertEqual(boards["north"]["ranked"], {
            "player": ["cedar-flex", "brook-left"],
            "sbc": ["spark-set"], "pack": ["crest"], "bundle": ["trio"]
        })
        self.assertEqual(boards["south"]["details"]["cedar-flex"]["buyers"], 7)
        self.assertEqual(self.details("cedar-flex")["buyers"], 24)
        self.assertAlmostEqual(self.details("cedar-flex")["lower_pct"], 7.4412)

    def test_demo_keeps_votes_scores_and_futgg_separate(self):
        rows = self.board()["details"]
        self.assertEqual(rows["cedar-flex"]["same_window_ranks"],
                         {"futbin": 5, "easysbc": 3, "window": "cycle-a"})
        self.assertEqual(rows["spark-set"]["buyers"], 15)
        self.assertEqual(rows["spark-set"]["community"][0]["sample"], 250)
        self.assertEqual(rows["trio"]["community"][0]["scope"], "formation-a")
        clean = deepcopy(self.data)
        for row in clean["items"]:
            row.pop("community", None)
        report = review.review(self.data, self.old)
        for platform in report["platforms"].values():
            for detail in platform["details"].values():
                detail.pop("community", None)
                detail.pop("same_window_ranks", None)
        self.assertEqual(report, review.review(clean, self.old))

    def test_usage_and_reward_do_not_transfer(self):
        self.item("spark-reward").update(usage_pct=100, buyers=80, visitors=80, price="8")
        self.assertIn("untradeable", self.details("spark-reward")["flags"])
        self.assertIn("spark-trade", self.board()["explore"]["player"])
        self.assertEqual(self.details("spark-trade")["buyers"], 0)
        self.assertIn("check_tradeability", self.details("ivy-new")["flags"])

    def test_same_window_ranks_are_context_only(self):
        sample = dict(source="futbin", metric="popular_rank", value=4,
                      window="cycle-a", observed_at=self.data["as_of"])
        other = dict(sample, source="easysbc", metric="trending_rank", value=1)
        before = self.board()
        self.item("spark-trade")["community"] = [sample, other]
        after = self.board()
        row = after["details"]["spark-trade"]
        self.assertEqual(row["same_window_ranks"], {"window": "cycle-a", "futbin": 4, "easysbc": 1})
        self.assertEqual(after["ranked"], before["ranked"])
        self.assertEqual(after["explore"], before["explore"])
        self.assertEqual(row["buyers"], 0)
        self.assertNotIn("community", after["details"]["spark-reward"])
        other["scope"] = "different-cohort"
        self.assertNotIn("same_window_ranks", self.details("spark-trade"))
        del other["scope"]
        other["window"] = "cycle-b"
        self.assertNotIn("same_window_ranks", self.details("spark-trade"))
        del other["window"], sample["window"]
        self.assertNotIn("same_window_ranks", self.details("spark-trade"))

    def test_community_evidence_keeps_change_and_eligibility_separate(self):
        when = self.data["as_of"]
        votes = dict(source="easysbc", metric="approval_pct", value=91, sample=123, observed_at=when)
        self.item("spark-set")["community"] = [votes]
        detail = review.review(self.data, self.old)["platforms"]["north"]["details"]
        self.assertEqual(detail["spark-set"]["change"], "unchanged")
        self.assertEqual(detail["spark-set"]["community"], [votes])
        self.assertEqual(detail["spark-set"]["buyers"], 15)
        self.assertNotIn("community", detail["spark-plus"])
        self.item("spark-reward")["community"] = [
            dict(source="easysbc", metric="usage_rank", scope="elite-st", value=1, observed_at=when)]
        self.assertIn("spark-reward", self.board()["hold"])

    def test_bad_community_evidence(self):
        rank = dict(source="easysbc", metric="trending_rank", value=2, observed_at=self.data["as_of"])
        for bad in ([], [None], [rank, rank], [dict(rank, value=True)], [dict(rank, value=0)],
                    [dict(rank, value=2.1)], [dict(rank, metric="usage_rank")],
                    [dict(rank, source="unknown")], [dict(rank, metric="approval_pct")],
                    [dict(rank, observed_at="2032-03-08T00:00:00Z")],
                    [dict(rank, sample=-2)], [dict(rank, url="private-marker")]):
            with self.subTest(bad=bad), self.assertRaises(review.Invalid):
                self.item("cedar-flex")["community"] = bad
                self.board()
        del self.item("cedar-flex")["community"]
        self.item("crest")["community"] = [rank]
        with self.assertRaises(review.Invalid):
            self.board()

    def test_single_buyer_is_exploratory_even_with_cost(self):
        self.item("dune-right")["cost"] = "2.00"
        self.assertEqual(self.details("dune-right")["notes"], ["needs_repeat_evidence"])
        self.assertIn("dune-right", self.board()["explore"]["player"])

    def test_price_unknown_zero_or_negative_spread(self):
        for price, reason in [(None, "no_paid_price"), ("0", "no_paid_price"),
                              ("11.9", "nonpositive_spread")]:
            self.item("cedar-flex")["price"] = price
            self.assertIn(reason, self.details("cedar-flex")["flags"])
            self.assertIn("check_members", self.details("trio")["flags"])

    def test_missing_counts_and_cost_are_unknown(self):
        self.item("brook-left").update(cost=None, buyers=None)
        row = self.details("brook-left")
        self.assertIsNone(row["lower_pct"])
        self.assertIsNone(row["spread"])
        self.assertIn("unknown_cost", row["notes"])
        self.item("brook-left").update(buyers=0, visitors=0)
        self.assertIsNone(self.details("brook-left")["lower_pct"])
        self.assertEqual(self.details("spark-trade")["lower_pct"], 0)

    def test_expiry_and_renewal_are_separate(self):
        data = review.review(self.data, self.old)
        detail = data["platforms"]["north"]["details"]
        self.assertEqual(detail["sunrise"]["flags"], ["expired"])
        self.assertEqual(detail["sunrise"]["change"], "updated")
        self.assertEqual(detail["crest"]["change"], "reissued")
        self.assertEqual(detail["crest"]["buyers"], 4)
        self.assertEqual(detail["spark-set"]["change"], "unchanged")
        self.assertEqual(detail["trio"]["change"], "new")
        self.assertEqual(data["missing"], ["north/fog"])

    def test_open_start_and_closed_end(self):
        row = self.item("crest")
        row["starts_at"] = self.data["as_of"]
        self.assertFalse(self.details("crest")["flags"])
        row["starts_at"] = "2032-03-07T12:00:01Z"
        self.assertIn("upcoming", self.details("crest")["flags"])
        del row["ends_at"]
        self.assertIn("check_end", self.details("crest")["flags"])

    def test_addons_do_not_compete_or_double_count(self):
        self.assertEqual(self.board()["addons"], {"spark-set": ["spark-plus"]})
        self.assertEqual(self.details("spark-set")["buyers"], 15)
        self.item("spark-set")["ends_at"] = self.data["as_of"]
        self.assertIn("check_parent", self.details("spark-plus")["flags"])
        self.assertEqual(self.board()["addons"], {})

    def test_unknown_parent_and_addon_chains(self):
        self.item("spark-plus")["parent"] = "other"
        self.assertIn("check_parent", self.details("spark-plus")["flags"])
        self.item("spark-plus")["parent"] = "spark-set"
        self.item("spark-set")["parent"] = "spark-plus"
        self.assertEqual(len(self.board()["addons"]), 0)

    def test_bundle_tradeoff_and_non_greedy_positions(self):
        pair = self.details("bridge")
        self.assertEqual(pair["slots"], {"brook-left": "left", "cedar-flex": "middle"})
        self.assertEqual(pair["extra_vs_largest"], "10.50")
        self.assertEqual(pair["saving"], "2.10")
        self.assertEqual(pair["spread_vs_largest"], "-0.05")
        self.assertIn("bridge", self.board()["explore"]["bundle"])
        self.assertIn("no_distinct_slots", self.details("crossing")["flags"])

    def test_bundle_deadline_and_anchor_uncertainty(self):
        self.item("brook-left")["ends_at"] = "2032-03-07T16:15:00+02:00"
        self.item("bridge")["ends_at"] = "2032-03-08T00:00:00Z"
        self.assertEqual(self.details("bridge")["review_by"], "2032-03-07T14:15:00+00:00")
        self.item("cedar-flex")["cost"] = None
        self.assertIsNone(self.details("bridge")["spread_vs_largest"])
        self.assertIn("unknown_comparison", self.details("bridge")["notes"])
        self.item("bridge")["cost"] = None
        self.assertIn("check_bundle_cost", self.details("bridge")["flags"])

    def test_bundle_no_cross_platform_or_duplicate_athlete(self):
        self.item("bridge")["platform"] = "south"
        south = review.review(self.data)["platforms"]["south"]
        self.assertIn("missing_player", south["details"]["bridge"]["flags"])
        self.item("brook-left")["person"] = "cedar"
        self.assertIn("same_person", self.details("trio")["flags"])

    def test_bundle_must_save_and_raise_basket(self):
        self.item("bridge")["price"] = "34.00"
        self.assertIn("no_saving", self.details("bridge")["flags"])
        self.item("bridge").update(price="21.40", cost="11.00")
        self.assertIn("no_basket_lift", self.details("bridge")["flags"])

    def test_matching_agrees_with_exhaustive_search(self):
        slots = ("a", "b", "c")
        choices = [c for n in (1, 2, 3) for c in itertools.combinations(slots, n)]
        for roles in itertools.product(choices, repeat=3):
            cards = [{"id": str(i), "roles": v} for i, v in enumerate(roles)]
            possible = any(len(set(p)) == 3 for p in itertools.product(*roles))
            match = review.role_assignment(cards)
            self.assertEqual(match is not None, possible)
            if match:
                self.assertEqual(len(set(match.values())), 3)
                self.assertTrue(all(match[str(i)] in roles[i] for i in range(3)))

    def test_bad_field_types_and_unknown_keys(self):
        for patch in ({"platform": "../a"}, {"tradeable": 1}, {"cost": 0.20}, {"cost": "10.004"},
                      {"price": "NaN"}, {"visitors": True}, {"usage_pct": 101}, {"usage_pct": False},
                      {"buyers": 221}, {"roles": []}, {"kind": []}, {"extra": "private-marker"},
                      {"ends_at": "2032-04-01"}, {"starts_at": "2032-04-31T05:50:00Z"}):
            data = deepcopy(self.data)
            data["items"][0].update(patch)
            with self.subTest(fields=list(patch)), self.assertRaises(review.Invalid):
                review.review(data)

    def test_bad_comparisons(self):
        for patch in ({"unit": "tokens"}, {"window_hours": 23}, {"as_of": self.data["as_of"]}):
            with self.assertRaises(review.Invalid):
                review.review(self.data, {**self.old, **patch})

    def test_duplicate_ids_and_members(self):
        self.data["items"].append(self.data["items"][0])
        with self.assertRaises(review.Invalid):
            self.board()
        self.data["items"].pop()
        self.item("bridge")["members"] = ["brook-left"] * 2
        with self.assertRaises(review.Invalid):
            self.board()

    def test_cli_rejects_invalid_input_without_echo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for data in ('{"test":"private-marker","test":1}', '{"note":"private-marker"}', '[}'):
                path.write_text(data, encoding="utf-8")
                proc = self.run_tool(path)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(proc.stdout, "")
                self.assertNotIn("private-marker", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)

    def test_cli_is_reproducible(self):
        first = self.run_tool(DEMO, "--previous", PREVIOUS)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stderr, "")
        self.data["items"].reverse()
        self.assertEqual(json.loads(first.stdout), review.review(self.data, self.old))

    @staticmethod
    def run_tool(*args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "scripts" / "review.py"), *args],
                              capture_output=True, text=True, check=False)


if __name__ == "__main__":
    unittest.main()
