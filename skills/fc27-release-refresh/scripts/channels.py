"""Prioritize catalog work for organic search and paid traffic. Local files only."""

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import median

import review
from review import Invalid, amount, display, identifier, instant, require

IDENTITY = {"player": {"person"}, "sbc": {"parent"}, "pack": {"round"}, "bundle": {"members"}}
PAGES = ("current", "stale", "missing", "wrong")
INTENTS = ("buy", "compare", "guide")
GROUPS = ("focus", "maintain", "test", "research", "hold")
COMMON = ("group", "kind", "rank_in_kind", "id", "action", "alerts", "review_by", "change",
          "parent", "person", "round", "members", "price", "saving", "extra_vs_largest",
          "buyers", "visitors", "lower_pct", "usage_pct", "usage_roles", "votes", "checks")
TEAM_FIELDS = {
    "seo": ("topic", "intent", "page", "impressions", "organic_clicks"),
    "ads": ("landing", "mature", "ad_clicks", "orders", "spend", "net_after_ads"),
}


def counts(data, *keys):
    for key in keys:
        if key in data:
            require(type(data[key]) is int and 0 <= data[key] <= 10**10, "invalid count")


def check_channels(row):
    counts(row, "votes", "member_orders")
    require("member_orders" not in row or row["kind"] == "bundle", "member orders need a bundle")
    require("available" not in row or type(row["available"]) is bool, "invalid availability")
    seo = row.get("seo", {})
    ads = row.get("ads", {})
    require(isinstance(seo, dict) and seo.keys() <= {"topic", "intent", "page", "clicks", "impressions"},
            "invalid search fields")
    require(isinstance(ads, dict) and ads.keys() <= {"landing", "mature", "clicks", "orders",
                                                     "spend", "contribution"}, "invalid ad fields")
    require("topic" not in seo or identifier(seo["topic"]), "invalid topic alias")
    require("intent" not in seo or seo["intent"] in INTENTS, "invalid intent")
    require("page" not in seo or seo["page"] in PAGES, "invalid page state")
    counts(seo, "impressions", "clicks")
    if "clicks" in seo and "impressions" in seo:
        require(seo["clicks"] <= seo["impressions"], "clicks exceed impressions")
    require("landing" not in ads or ads["landing"] in ("ready", "wrong", "missing"),
            "invalid landing state")
    require("mature" not in ads or type(ads["mature"]) is bool, "invalid maturity")
    counts(ads, "orders", "clicks")
    for field in ("spend", "contribution"):
        if field in ads:
            value = ads[field]
            require(isinstance(value, str), "expected amount string")
            unsigned = value.removeprefix("-") if field == "contribution" else value
            require(review.MONEY.fullmatch(unsigned), "invalid amount")


def match_signals(snapshot, catalog, signals):
    if signals is None:
        return {}
    require(isinstance(signals, dict) and signals.keys() == review.HEADER, "invalid signal header")
    require(type(signals["version"]) is int and type(signals["window_hours"]) is int and
            all(signals[k] == snapshot[k] for k in review.HEADER - {"items"}),
            "signal version, timestamp, window or unit differs")
    require(isinstance(signals["items"], list), "expected signal rows")
    matched = {}
    for number, row in enumerate(signals["items"], 1):
        try:
            require(isinstance(row, dict) and identifier(row.get("platform")) and identifier(row.get("id")),
                    "invalid signal identity")
            key = row["platform"], row["id"]
            require(key in catalog and key not in matched, "unknown or repeated signal row")
            item = catalog[key]
            fields = IDENTITY[item["kind"]]
            common = {"platform", "id", "kind", "seo", "ads", "votes", "available", "member_orders"}
            require(row.keys() <= fields | common, "unexpected signal field")
            require(row.get("kind") == item["kind"] and
                    all((k in row) == (k in item) and row.get(k) == item.get(k)
                        for k in fields - {"members"}), "wrong edition, parent or round")
            if "members" in fields:
                members = row.get("members")
                require(isinstance(members, list) and all(identifier(x) for x in members)
                        and sorted(members) == sorted(item["members"]), "bundle differs")
            check_channels(row)
        except Invalid as exc:
            raise Invalid(f"signal {number}: {exc}") from None
        matched[key] = row
    return matched


def availability(row, catalog, matched):
    related = [row["id"], *row.get("members", [])]
    if "parent" in row:
        related.append(row["parent"])
    keys = [(row["platform"], key) for key in related]
    unavailable = any(matched.get(key, {}).get("available") is False for key in keys)
    end = min((instant(catalog[key]["ends_at"]) for key in keys
               if key in catalog and "ends_at" in catalog[key]), default=None)
    return end, unavailable


def usage_roles(catalog, matched, platforms):
    """Flag paid editions that sustain usage at a higher price in the same slot."""
    peers = defaultdict(list)
    for (platform, key), row in catalog.items():
        if (row["kind"] != "player" or row.get("usage_pct") is None
                or platforms[platform]["details"][key]["flags"]
                or matched.get((platform, key), {}).get("available") is False):
            continue
        for role in row["roles"]:
            peers[platform, role].append((key, amount(row, "price"), row["usage_pct"]))
    result = defaultdict(list)
    for (platform, role), items in sorted(peers.items()):
        if len(items) < 3:
            continue
        price_mid = median(p for _, p, _ in items)
        usage_mid = median(u for _, _, u in items)
        for key, price, usage in items:
            if price > price_mid and usage > 0 and usage >= usage_mid:
                result[platform, key].append(role)
    return result


def search_action(r, shared, short):
    if "untradeable" in r["checks"] and r["intent"] == "guide":
        return "maintain", "guide_only"
    if r["parent"]:
        return "maintain", "attach_to_parent"
    if shared:
        return "maintain", "map_topic"
    if short:
        return "maintain", "update_hub"
    if not r["page"] or not r["intent"] or not r["topic"]:
        return "research", "map_intent"
    if r["intent"] == "guide":
        return "maintain", "guide_only"
    if r["page"] == "current":
        return "maintain", "monitor_page"
    if not (r["impressions"] or r["organic_clicks"]):
        return "research", "verify_search_demand"
    if r["buyers"] == 0:
        return "research", "check_intent"
    action = "refresh_page" if r["page"] == "stale" else "plan_page"
    return ("test" if r["checks"] else "focus"), action


def ad_action(r):
    spend = amount(r, "spend")
    if spend:
        if not r["mature"]:
            return "maintain", "wait_for_attribution"
        net = amount(r, "net_after_ads")
        if net is None:
            return "research", "check_contribution"
        if not r["orders"] or not r["ad_clicks"] or r["buyers"] == 0:
            return "research", "check_attribution"
    if r["parent"]:
        return "maintain", "attach_to_parent"
    if not r["landing"]:
        return "research", "verify_landing"
    if "unknown_cost" in r["checks"]:
        return "research", "check_cost"
    if spend:
        if r["orders"] < 2:
            return "maintain", "gather_evidence"
        return "focus", "maintain_winner"
    if r["ad_clicks"] or r["orders"]:
        return "research", "check_spend"
    if r["checks"]:
        return "research", "verify_demand"
    return "test", "test_exact"


def alerts(team, row, flags, short):
    """Multiple corrections can coexist, even on offers excluded from promotion."""
    if "missing" in flags:
        return ["verify_missing"]
    result = []
    if "expired" in flags or short:
        result.append("review_expiry")
    if "unavailable" in flags:
        result.append("check_live_claims")
    if team == "seo":
        if row["page"] == "wrong":
            result.append("check_destination")
    else:
        if row["landing"] in ("wrong", "missing"):
            result.append("check_landing")
        spend = amount(row, "spend")
        net = amount(row, "net_after_ads")
        if spend and row["mature"] and net is not None and net <= 0:
            result.append("review_loss")
        if spend and flags and not result:
            result.append("check_eligibility")
    return result


def decide(team, row, flags, shared, short):
    if row["change"] == "missing":
        return "maintain", "verify_missing"
    if "expired" in flags:
        return "maintain", "review_expiry"
    if "check_destination" in row["alerts"]:
        return "maintain", "check_destination"
    # Acquisition guides may explain how a free reward is earned.
    guide = (team == "seo" and row["intent"] == "guide" and "untradeable" in flags
             and set(flags) <= {"untradeable", "no_paid_price", "nonpositive_spread"})
    if flags and not guide and flags != ["check_bundle_cost"]:
        return "hold", "check_offer"
    if team == "ads" and row["alerts"]:
        return "maintain", row["alerts"][0]
    if {"check_bundle_cost", "check_incremental_value", "unknown_comparison"} & set(row["checks"]):
        return "research", "check_increment"
    if team == "seo":
        return search_action(row, shared, short)
    return ad_action(row)


def metrics(team, source):
    if team == "seo":
        return dict(topic=source.get("topic"), intent=source.get("intent"), page=source.get("page"),
                    organic_clicks=source.get("clicks"), impressions=source.get("impressions"))
    spend, contribution = amount(source, "spend"), amount(source, "contribution")
    net = None if spend is None or contribution is None else contribution - spend
    return dict(landing=source.get("landing"), mature=source.get("mature"),
                ad_clicks=source.get("clicks"), orders=source.get("orders"),
                spend=display(spend), net_after_ads=display(net))


def order(row):
    """Separate action queues, then evidence from this channel and edition only."""
    group = row["group"]
    impact = 0
    if group == "focus" and "net_after_ads" in row:
        impact = -amount(row, "net_after_ads")
    if group == "maintain" and "spend" in row:
        impact = -(amount(row, "spend") or 0)
    return (not row["alerts"], GROUPS.index(group), impact, -(row.get("impressions") or 0),
            -(row["lower_pct"] or 0), -(row["buyers"] or 0),
            -row.get("member_orders", 0) if group == "research" else 0,
            group == "research" and not row["usage_roles"], -(row["votes"] or 0),
            -(row["usage_pct"] or 0), row["id"])


def shortlist(rows, limit):
    """Budget routine work separately from urgent checks. Preserve full-list ranks."""
    used = Counter()
    for row in rows:
        if row["alerts"]:
            yield row
            continue
        if row["group"] == "hold":
            continue
        if row["group"] == "research" and row["change"] not in ("new", "reissued"):
            evidence = ("impressions", "organic_clicks", "ad_clicks", "orders",
                        "buyers", "member_orders", "votes", "usage_pct")
            if not any(row.get(k) for k in evidence) and not amount(row, "spend"):
                continue
        bucket = (row["group"], row["kind"])
        if used[bucket] < limit:
            used[bucket] += 1
            yield row


def plan(snapshot, signals=None, previous=None, *, team="both", seo_hours=72, ads_hours=24, top=None):
    require(top is None or (type(top) is int and top > 0), "expected a positive shortlist size")
    report = review.review(snapshot, previous)
    now, catalog = review.index(snapshot)
    old = review.index(previous)[1] if previous is not None else {}
    matched = match_signals(snapshot, catalog, signals)
    teams = tuple(TEAM_FIELDS) if team == "both" else (team,)
    hours = {"seo": seo_hours, "ads": ads_hours}
    require(all(t in TEAM_FIELDS for t in teams), "invalid team")
    require(all(type(n) is int and n >= 0 for n in hours.values()), "expected nonnegative lead hours")
    topics = Counter((p, s["seo"]["topic"]) for (p, key), s in matched.items()
                     if s.get("seo", {}).get("topic") and "parent" not in catalog[p, key]
                     and not report["platforms"][p]["details"][key]["flags"]
                     and not availability(catalog[p, key], catalog, matched)[1])
    standouts = usage_roles(catalog, matched, report["platforms"])
    boards = {}
    for platform, key in sorted(catalog.keys() | old.keys()):
        board = boards.setdefault(platform, {t: [] for t in teams})
        item = catalog.get((platform, key))
        source = matched.get((platform, key), {})
        if item is None:
            item = old[platform, key]
            info = {"change": "missing", "flags": ["missing"], "notes": []}
            end = None
        else:
            info = report["platforms"][platform]["details"][key]
            end, unavailable = availability(item, catalog, matched)
            if end is not None and end <= now and "expired" not in info["flags"]:
                info["flags"].append("expired")
            if unavailable:
                info["flags"].append("unavailable")
        for channel in teams:
            checks = info["flags"] + info["notes"]
            row = dict(id=key, kind=item["kind"], parent=item.get("parent"),
                       person=item.get("person"), members=item.get("members"), round=item.get("round"),
                       price=None if info.get("change") == "missing" else display(amount(item, "price")),
                       saving=info.get("saving"), extra_vs_largest=info.get("extra_vs_largest"),
                       usage_roles=standouts[platform, key],
                       change=info.get("change"), checks=checks, votes=source.get("votes"),
                       review_by=end.isoformat() if end else None,
                       **{k: info.get(k) for k in ("buyers", "visitors", "lower_pct", "usage_pct")},
                       **metrics(channel, source.get(channel, {})))
            if "member_orders" in source:
                row["member_orders"] = source["member_orders"]
            short = end is not None and (end - now).total_seconds() <= hours[channel] * 3600
            shared = topics[platform, row.get("topic")] > 1
            row["alerts"] = alerts(channel, row, info["flags"], short)
            row["group"], row["action"] = decide(channel, row, info["flags"], shared, short)
            board[channel].append(row)
    for board in boards.values():
        for rows in board.values():
            rows.sort(key=order)
            ranks = Counter()
            for row in rows:
                bucket = (row["group"], row["kind"])
                ranks[bucket] += 1
                row["rank_in_kind"] = ranks[bucket]
            if top is not None:
                rows[:] = shortlist(rows, top)
    if top is not None:
        report["top"] = top
    return {**{k: v for k, v in report.items() if k != "platforms"},
            "lead_hours": {t: hours[t] for t in teams}, "platforms": boards}


def export_csv(result):
    teams = result["lead_hours"]
    fields = ["team", "platform", "as_of", "window_hours", "unit", "lead_hours", *COMMON]
    for team in teams:
        fields.extend(TEAM_FIELDS[team])
    if any("member_orders" in row for board in result["platforms"].values()
           for tasks in board.values() for row in tasks):
        fields.append("member_orders")
    writer = csv.DictWriter(sys.stdout, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for platform, board in result["platforms"].items():
        for team, tasks in board.items():
            for row in tasks:
                writer.writerow(dict(row, team=team, platform=platform, as_of=result["as_of"],
                                     window_hours=result["window_hours"], unit=result["unit"],
                                     lead_hours=teams[team], checks="|".join(row["checks"]),
                                     alerts="|".join(row["alerts"]), usage_roles="|".join(row["usage_roles"]),
                                     members="|".join(row["members"] or [])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--signals", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--team", choices=("seo", "ads", "both"), default="both")
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    parser.add_argument("--seo-hours", type=int, default=72, help="minimum runway for a new page")
    parser.add_argument("--ads-hours", type=int, default=24, help="minimum runway for a paid test")
    parser.add_argument("--top", type=int, help="routine picks per group and kind, plus every alert")
    args = parser.parse_args()

    def optional(path):
        if path is None:
            return None
        data = review.read_snapshot(path)
        require(isinstance(data, dict), "expected an object")
        return data

    try:
        result = plan(review.read_snapshot(args.snapshot), optional(args.signals), optional(args.previous),
                      team=args.team, seo_hours=args.seo_hours, ads_hours=args.ads_hours, top=args.top)
    except Invalid as exc:
        parser.error(str(exc))
    except (OSError, ValueError, RecursionError):
        parser.error("cannot read valid UTF-8 JSON")
    if args.format == "csv":
        export_csv(result)
    else:
        print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
