"""Review one local catalog snapshot. Python 3.10+ standard library only."""

import argparse
import json
import math
import re
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from statistics import NormalDist

KINDS = {
    "player": {"person", "roles", "tradeable", "usage_pct"},
    "sbc": {"parent"},
    "pack": {"round"},
    "bundle": {"members"},
}
FIELDS = {
    "platform", "id", "kind", "price", "cost", "starts_at", "ends_at",
    "buyers", "visitors", "community",
}
# Only compare like metrics. None of these observations enter the paid ranking.
COMMUNITY = {
    ("futbin", "popular_rank"): ("player",),
    ("futgg", "trending_rank"): ("player",),
    ("easysbc", "trending_rank"): ("player", "sbc"),
    ("easysbc", "usage_rank"): ("player",),
    ("easysbc", "meta_rating"): ("player",),
    ("easysbc", "approval_pct"): ("sbc",),
    ("easysbc", "tactic_score"): ("bundle",),
}
HEADER = {"version", "as_of", "unit", "window_hours", "items"}
ID = re.compile(r"[a-z][a-z0-9_-]{0,47}")
MONEY = re.compile(r"(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                   r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
Z = NormalDist().inv_cdf(0.975)


class Invalid(ValueError):
    """An input failed validation. Diagnostics never echo field values."""


def require(condition, reason):
    if not condition:
        raise Invalid(reason)


def unique_pairs(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "duplicate JSON key")
        result[name] = value
    return result


def read_snapshot(path):
    require(path.is_file(), "expected a local file")
    with path.open("rb") as source:
        raw = source.read(8 * 1024 * 1024 + 1)
    require(len(raw) <= 8 * 1024 * 1024, "snapshot exceeds 8 MiB")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_pairs)


def instant(value):
    require(isinstance(value, str) and STAMP.fullmatch(value), "expected timestamp with offset")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise Invalid("invalid timestamp") from None


def identifier(value):
    return isinstance(value, str) and ID.fullmatch(value)


def check_community(item, now):
    observations = item["community"]
    require(isinstance(observations, list) and observations, "expected community observations")
    seen = set()
    fields = {"source", "metric", "value", "observed_at", "sample", "scope", "window"}
    for obs in observations:
        require(isinstance(obs, dict) and obs.keys() <= fields, "invalid community fields")
        source, metric = obs.get("source"), obs.get("metric")
        require(identifier(source) and identifier(metric)
                and item["kind"] in COMMUNITY.get((source, metric), ()), "unsupported community metric")
        require((source, metric) not in seen, "duplicate community metric")
        seen.add((source, metric))
        require(instant(obs.get("observed_at")) <= now, "future observation")
        for key in ("scope", "window"):
            if key in obs:
                require(identifier(obs[key]), "expected community alias")
        if metric in ("usage_rank", "tactic_score"):
            require("scope" in obs, "missing cohort or formation")
        if "sample" in obs:
            require(type(obs["sample"]) is int and 0 < obs["sample"] <= 10**10, "invalid sample size")
        value = obs.get("value")
        if metric.endswith("_rank"):
            require(type(value) is int and value > 0, "invalid ordinal rank")
        else:
            require(type(value) in (int, float) and 0 <= value <= 100, "invalid community score")


def add_context(result, observations):
    result["community"] = observations
    ranks = {o["source"]: o for o in observations if o["metric"] in ("popular_rank", "trending_rank")}
    left, right = ranks.get("futbin"), ranks.get("easysbc")
    if (left and right and left.get("window") and left["window"] == right.get("window")
            and left.get("scope") == right.get("scope")):
        result["same_window_ranks"] = dict(window=left["window"], futbin=left["value"],
                                           easysbc=right["value"])


def check_item(item):
    require(isinstance(item, dict), "expected an item object")
    kind = item.get("kind")
    require(isinstance(kind, str) and kind in KINDS, "invalid kind")
    require(item.keys() <= FIELDS | KINDS[kind], "unknown or misplaced field")
    for field in ("platform", "id"):
        require(identifier(item.get(field)), "invalid platform or id")
    for field in ("price", "cost"):
        if item.get(field) is not None:
            require(isinstance(item[field], str) and MONEY.fullmatch(item[field]),
                    "expected a nonnegative amount string with up to two decimal places")
    for field in ("visitors", "buyers"):
        if item.get(field) is not None:
            require(type(item[field]) is int and 0 <= item[field] <= 10**10,
                    "invalid audience count")
    visitors, buyers = item.get("visitors"), item.get("buyers")
    if visitors is not None and buyers is not None:
        require(buyers <= visitors, "buyers exceed visitors")
    start = instant(item["starts_at"]) if "starts_at" in item else None
    end = instant(item["ends_at"]) if "ends_at" in item else None
    require(not (start and end) or start < end, "invalid offer window")
    if kind == "player":
        require(identifier(item.get("person")), "expected player identity")
        require(type(item.get("tradeable")) in (bool, type(None)), "invalid tradeable flag")
        usage = item.get("usage_pct")
        if usage is not None:
            require(type(usage) in (int, float) and 0 <= usage <= 100, "invalid usage percent")
    if kind == "pack":
        require(identifier(item.get("round")), "expected pack round")
    if "parent" in item:
        require(identifier(item["parent"]) and item["parent"] != item["id"], "invalid parent")
    if kind in ("player", "bundle"):
        field = "roles" if kind == "player" else "members"
        names = item.get(field)
        minimum, limit = (1, 16) if kind == "player" else (2, 11)
        require(isinstance(names, list) and minimum <= len(names) <= limit
                and all(identifier(n) for n in names) and len(set(names)) == len(names),
                "invalid or duplicate roles or members")


def index(snapshot):
    require(isinstance(snapshot, dict) and snapshot.keys() == HEADER, "invalid top-level fields")
    require(type(snapshot["version"]) is int and snapshot["version"] == 1, "expected version 1")
    require(identifier(snapshot["unit"]), "invalid unit")
    width = snapshot["window_hours"]
    require(type(width) is int and width > 0, "invalid window_hours")
    now = instant(snapshot["as_of"])
    rows = snapshot["items"]
    require(isinstance(rows, list), "expected items array")
    catalog = {}
    for number, row in enumerate(rows, 1):
        try:
            check_item(row)
            if "community" in row:
                check_community(row, now)
            key = (row["platform"], row["id"])
            require(key not in catalog, "duplicate platform and id")
        except Invalid as exc:
            raise Invalid(f"item {number}: {exc}") from None
        catalog[key] = row
    return now, catalog


def amount(row, field):
    return None if row.get(field) is None else Decimal(row[field])


def display(value):
    return None if value is None else format(value, ".2f")


def eligibility(row, now):
    flags = []
    if "starts_at" in row and now < instant(row["starts_at"]):
        flags.append("upcoming")
    if "ends_at" in row and now >= instant(row["ends_at"]):
        flags.append("expired")
    if row["kind"] in ("pack", "sbc") and "ends_at" not in row:
        flags.append("check_end")
    if row["kind"] == "player" and row.get("tradeable") is not True:
        flags.append("untradeable" if row.get("tradeable") is False else "check_tradeability")
    price, cost = amount(row, "price"), amount(row, "cost")
    if price is None or price == 0:
        flags.append("no_paid_price")
    if price is not None and cost is not None and price <= cost:
        flags.append("nonpositive_spread")
    return flags


def role_assignment(cards):
    """Find a matching to distinct position slots, allowing a flexible player to move."""
    slots = {}

    def place(card, seen):
        for slot in sorted(card["roles"]):
            if slot in seen:
                continue
            seen.add(slot)
            if slot not in slots or place(slots[slot], seen):
                slots[slot] = card
                return True
        return False

    if all(place(card, set()) for card in cards):
        return {card["id"]: slot for slot, card in sorted(slots.items())}
    return None


def bundle_review(row, catalog, now, result):
    flags = result["flags"]
    cards = [catalog.get((row["platform"], key)) for key in row["members"]]
    if any(c is None or c["kind"] != "player" for c in cards):
        flags.append("missing_player")
        return
    if len({c["person"] for c in cards}) != len(cards):
        flags.append("same_person")
    if any(eligibility(c, now) for c in cards):
        flags.append("check_members")
    result["slots"] = role_assignment(cards)
    if result["slots"] is None:
        flags.append("no_distinct_slots")
    if flags:
        return
    price = amount(row, "price")
    prices = [amount(c, "price") for c in cards]
    result["single_total"] = display(sum(prices))
    result["saving"] = display(sum(prices) - price)
    result["extra_vs_largest"] = display(price - max(prices))
    # Compare with the best known spread in a tie for the highest price.
    anchors = [c for c in cards if amount(c, "price") == max(prices)]
    costs = [amount(c, "cost") for c in anchors]
    total_cost = amount(row, "cost")
    delta = None
    if total_cost is not None and None not in costs:
        delta = price - total_cost - (max(prices) - min(costs))
    result["spread_vs_largest"] = display(delta)
    if price >= sum(prices):
        flags.append("no_saving")
    if price <= max(prices):
        flags.append("no_basket_lift")
    if total_cost is None:
        flags.append("check_bundle_cost")
    if "ends_at" in row or any("ends_at" in c for c in cards):
        deadlines = [instant(c["ends_at"]) for c in [row, *cards] if "ends_at" in c]
        result["review_by"] = min(deadlines).isoformat()


def lower_bound(buyers, visitors):
    """Lower end of a two-sided 95% Wilson interval."""
    if not visitors or buyers is None:
        return None
    if buyers == 0:
        return 0.0
    p = buyers / visitors
    margin = Z * math.sqrt((p * (1 - p) + Z**2 / (4 * visitors)) / visitors)
    return max(0.0, (p + Z**2 / (2 * visitors) - margin) / (1 + Z**2 / visitors))


def identity(row):
    return tuple(row.get(k) for k in ("kind", "person", "parent", "round")) + (
        tuple(sorted(row.get("members", []))),)


def inspect(row, catalog, now):
    result = {"kind": row["kind"], "flags": eligibility(row, now)}
    price, cost = amount(row, "price"), amount(row, "cost")
    result["spread"] = display(None if price is None or cost is None else price - cost)
    if row["kind"] == "bundle":
        bundle_review(row, catalog, now, result)
    if "parent" in row:
        parent = catalog.get((row["platform"], row["parent"]))
        if parent is None or parent["kind"] != "sbc" or "parent" in parent or eligibility(parent, now):
            result["flags"].append("check_parent")
    buyers, visitors = row.get("buyers"), row.get("visitors")
    score = lower_bound(buyers, visitors)
    result.update(buyers=buyers, visitors=visitors,
                  lower_pct=None if score is None else round(100 * score, 4))
    notes = []
    if cost is None:
        notes.append("unknown_cost")
    if score is None:
        notes.append("missing_rate")
    if buyers is not None and buyers < 2:
        notes.append("needs_repeat_evidence")
    if "spread_vs_largest" in result:
        difference = result["spread_vs_largest"]
        if difference is None:
            notes.append("unknown_comparison")
        elif Decimal(difference) <= 0:
            notes.append("check_incremental_value")
    result["notes"] = notes
    if "usage_pct" in row:
        result["usage_pct"] = row["usage_pct"]
    if "ends_at" in row:
        result["ends_at"] = row["ends_at"]
    return result, score


def catalog_fields(row):
    return {k: v for k, v in row.items() if k != "community"}


def review(snapshot, previous=None):
    now, catalog = index(snapshot)
    report = {k: snapshot[k] for k in ("as_of", "unit", "window_hours")}
    old, old_time = {}, None
    if previous is not None:
        old_time, old = index(previous)
        require(old_time < now, "previous snapshot must be older")
        require(all(snapshot[k] == previous[k] for k in ("unit", "window_hours")),
                "incompatible units or observation windows")
        report["previous_as_of"] = previous["as_of"]
        report["missing"] = [f"{a}/{b}" for a, b in sorted(old.keys() - catalog.keys())]
    boards = {}
    for (platform, key), row in sorted(catalog.items()):
        board = boards.setdefault(platform, {
            "ranked": defaultdict(list), "explore": defaultdict(list),
            "addons": defaultdict(list), "hold": [], "details": {},
        })
        result, score = inspect(row, catalog, now)
        if previous is not None:
            prior = old.get((platform, key))
            if prior is None:
                result["change"] = "new"
            elif identity(row) != identity(prior):
                result["change"] = "reissued"
            elif catalog_fields(prior) != catalog_fields(row) or inspect(prior, old, old_time)[0] != result:
                result["change"] = "updated"
            else:
                result["change"] = "unchanged"
        if "community" in row:
            add_context(result, row["community"])
        board["details"][key] = result
        kind = row["kind"]
        if result["flags"]:
            board["hold"].append(key)
        elif "parent" in row:
            board["addons"][row["parent"]].append(key)
        elif result["notes"]:
            board["explore"][kind].append(key)
        else:
            board["ranked"][kind].append((-score, -row["buyers"], key))
    for board in boards.values():
        board["ranked"] = {kind: [i for _, _, i in sorted(entries)]
                           for kind, entries in board["ranked"].items()}
    report["platforms"] = boards
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    try:
        current = read_snapshot(args.snapshot)
        prior = read_snapshot(args.previous) if args.previous is not None else None
        if args.previous is not None:
            require(isinstance(prior, dict), "expected previous snapshot object")
        print(json.dumps(review(current, prior), indent=2, sort_keys=True, allow_nan=False))
    except Invalid as error:
        parser.error(str(error))
    except (OSError, ValueError, RecursionError):
        parser.error("cannot read a valid UTF-8 JSON snapshot")


if __name__ == "__main__":
    main()
