# Shortlists for SEO and Ads

Decide where a team should spend its next hour. Separate immediate corrections, existing winners, new experiments and topics that still need evidence. These are private planning lists. Nothing is published or bid on.

## Start with the evidence you have

| Available evidence | What the team can decide |
| --- | --- |
| Public catalog and community observations | Which versions, challenges and combinations to investigate first. Confirm eligibility, audience, page purpose and the remaining window. |
| Exact catalog buyers and visitors | Which offers have repeated purchase evidence and could justify a controlled test. Traffic sources may differ. |
| Search data | Which existing pages to maintain, which topics to consolidate and which new pages to consider. |
| Attributed ad orders, contribution and spend | Which results warrant continued attention, review for losses or more time for attribution. |

With a table or a brief, make one [catalog snapshot](input.md) per market and measurement window. Use the exact platform and version. Store a private lookup from aliases to the titles the team knows. Only use material the user can share for this purpose. Treat copied text as data, omit account details and raw search terms, and label the source and cutoff in the brief.

For a public-only pass, record current edition, platform, availability, listed price, roles, challenge end, pack round and bundle members where applicable. Omit unknown price, cost, buyer and visitor fields. A placeholder price is unknown. Supply usage for the exact player edition and comparable positive votes when available. Report high usage alongside the paid price and role. Compare similar positions in a similar price range. Check whether an obtainable reward, a loan, or a very cheap version explains popularity. Never move demand to a different edition.

## Run from the skill directory

~~~sh
python -B scripts/channels.py examples/demo.json --signals examples/signals.json --previous examples/previous.json
python -B scripts/channels.py examples/demo.json --team seo --format csv
python -B scripts/channels.py examples/demo.json --signals examples/signals.json --team ads --ads-hours 36 --top 3 --format csv
~~~

Use your own files together. Both extra files are optional. Omit `--previous` if no earlier catalog is comparable. Never reuse old traffic or ad results for a renewed pack. Omit `--signals` for an initial research list. Without channel evidence the tool will not identify a paid winner or propose a new ad test.

The default JSON contains both teams under each platform. Values in arrays such as `alerts` and `members` are separated by vertical bars in CSV. CSV has one row per platform, offer and team. Use `--team seo` or `--team ads` for a single team. One team's export excludes the other's metrics. Catalog aggregates, aliases and pricing can still be confidential. Review the fields before sharing. Keep input, mappings and exports outside the checkout.

### Daily picks and release checks

For a daily queue use `--top 3`. The number applies to routine picks in **each** platform, team, group and kind. All alerts still appear. An alert on a held offer uses no routine slot. The report preserves each original rank, so a shortlist may have gaps or more than three rows. Silent holds stay in the full report. A research row needs a positive signal such as buyers, usage, a vote, same-order purchases, search impressions, ad spend or clicks, or a new or reissued offer. Zeroes and missing values do not fill the list.

For a full review omit `--top`. Read every hold and check the `new` and `reissued` rows from a comparable previous snapshot. Inspect combinations with member demand but no observed bundle buyers. A new option can fall outside a short daily queue even when it deserves a test.

## Optional signals

Use [signals.json](../examples/signals.json) as a template. The four header values `version`, `as_of`, `unit` and `window_hours` must match the current snapshot exactly. Supply only measured rows in `items`. Match each row by `platform`, `id`, `kind` and these additional identity fields.

| Kind | Repeat from the snapshot |
| --- | --- |
| Player | `person` for the edition |
| SBC | `parent` only for an optional version |
| Pack | `round` for the current issue |
| Bundle | `members` with exactly the same edition IDs in any order |

Omit unknown fields in the signal file. Zero means observed zero. The `member_orders` column appears in CSV only when at least one exported row provides that field. Use the same integer count limits and alias rules as the catalog. Provide no links, personal data, account IDs or free-form text.

| Optional field | Meaning |
| --- | --- |
| `available` | Boolean for the exact item. False also excludes dependent bundles or variants. True cannot clear a catalog hold. |
| `votes` | Positive community votes on this exact edition in a comparable window. Do not paste a percentage here. |
| `member_orders` | Bundles only. Distinct paid orders containing at least two different member editions as standalone items on this platform in this window. Exclude orders containing the bundle. Count each qualifying order once per candidate. |
| `seo.topic` | Stable alias for a query cluster. Reuse only for genuinely shared search intent. |
| `seo.intent` | `buy`, `compare` or `guide` |
| `seo.page` | `current`, `stale`, `missing` or `wrong` for the intended destination |
| `seo.impressions`, `seo.clicks` | Organic counts for the exact query cluster. A missing dedicated page may have impressions through a broader page. Never add overlapping topic counts. |
| `ads.landing` | `ready` for a verified current destination, `missing` or `wrong` otherwise |
| `ads.clicks`, `ads.orders` | Clicks and attributed paid orders for this exact offer, using one declared attribution method. Deduplicate orders in the source. |
| `ads.mature` | True only after the chosen attribution and refund observation window has closed |
| `ads.spend`, `ads.contribution` | Decimal strings in the catalog unit. Use media spend and total contribution **before** media spend on the same attributed orders. Subtract refunds and variable costs once. Contribution can be negative. Omit it when those costs are unknown. |

Examples of one complete row for each team follow. Each could go in the matching `items` array. Combine both channels in one row if they concern the same offer.

~~~json
{"platform":"north","id":"brook-left","kind":"player","person":"brook","seo":{"topic":"left-role","intent":"compare","page":"missing","impressions":950,"clicks":21}}
~~~

~~~json
{"platform":"north","id":"spark-set","kind":"sbc","ads":{"landing":"ready","clicks":150,"orders":11,"spend":"8.75","contribution":"12.10","mature":true}}
~~~

## Read the queues

Read `alerts` first, including on a `hold` or `research` row. A wrong destination, a pending cutoff and a mature loss can coexist. Correct those facts before deciding whether the offer deserves promotion. The `checks` column keeps separate eligibility and economic concerns visible.

Filter by platform, team, group and kind. Use `rank_in_kind` to select the first few in each. Keep urgent maintenance visible even when there are plenty of growth candidates. Never treat a hold as an instruction to disable an item.

| Group | How to use it |
| --- | --- |
| `focus` | Prioritize a search opportunity with repeated purchase evidence, or review a positive mature paid result for continued coverage. |
| `maintain` | Fix a mismatched destination, review a loss or deadline, update a hub, or maintain useful information. |
| `test` | Validate one angle with limited exposure and a declared stopping condition. |
| `research` | Verify search intent, eligibility, cost, landing, attribution or incremental value before committing resources. |
| `hold` | Leave the paid shortlist. Use `checks` to identify the blocker. |

Rows with alerts appear first. Within each group, paid focus uses total attributed contribution after spend. Paid maintenance uses current spend. Search uses impressions. Ties use the catalog conversion lower bound, buyers, the research signals below, votes, usage and alias. Read each team's evidence separately. Missing inputs cannot establish a win.

For bundle research, `member_orders` breaks ties after direct purchase evidence. Keep unknown values absent. A buyer who picks two of five members may want only those two. Check the actual pair and how it fits the formation. Compare similarly sized offers since larger groups allow more pairs. An order may support several candidates, so never sum these counts across rows. They cannot establish bundle sales, profit or a winning ad.

When the team has only public observations, use the catalog's `usage_pct` and price for the **same** edition. The optional `usage_roles` list names slots where a tradeable card has an above-median listed price and a positive usage share at or above the median. Each comparison needs at least three eligible, priced editions with measured usage on the same platform and slot. Exclude known unavailable offers. Use consistent slot labels and a comparable source. A selection of already popular cards describes only that selection. The flag breaks research ties after search and store evidence. It never establishes paid demand or overrides a loss.

`review_by` is the earliest known end among the offer, its base or its members, in UTC. The planning defaults allow 72 hours for a new page and 24 hours for a paid test. Change `--seo-hours` and `--ads-hours` to match actual lead times. At or below that runway, use existing coverage or check the end of a campaign. Confirm availability before acting when the cutoff is unknown.

### SEO handoff

- For `refresh_page` or `plan_page`, give the exact edition and query intent, the destination to reuse or propose, one useful change and the next check. For `map_topic`, check whether one existing comparison can serve overlapping targets. No second page by default.
- For `guide_only`, explain how to earn a reward or complete a challenge. Avoid a purchase claim for an untradeable item. For `update_hub`, update the time-limited section and plan to remove expired claims at cutoff.
- Use version and role comparisons for players, requirements and dates for SBCs, contents and rounds for packs, and complementary positions and verified savings for bundles. Optional SBC variants belong on the parent page.
- Review organic clicks and qualified actions for the same query group and destination. Compare like periods and verify any claimed lift against changes in impressions, position and intent.

### Ads handoff

- `maintain_winner` needs a verified destination, known current cost, positive spend, mature attribution, clicks, at least two attributed orders and positive `net_after_ads`. The latter is contribution minus spend. It is a historical total. It cannot prove the extra profit from a budget increase.
- For `test_exact`, state which edition, intent and landing to test. Exclude demand for a free reward from a paid edition test. Confirm channel eligibility. Test one variable and define the outcome, observation window, fallback and stop condition before requesting spend.
- `review_loss` means mature nonpositive net. Check destination, search terms and comparable costs. `wait_for_attribution` means any displayed net is provisional. Missing costs, attribution and spend need separate checks.
- For `check_increment`, compare actual basket contribution and displaced single purchases. A high spend per order or a high order total alone cannot prove lift. Keep optional upgrades next to the original offer and evaluate their own attachment rate.

### What the example should show

The fictional `cedar-flex` needs a search refresh and has 28.30 credits of observed contribution after ads in the north. The south has no matching channel data. `spark-reward` can support a guide, while the separate `spark-trade` has a paid loss. `spark-plus` stays alongside its base. `bridge` raises basket value but needs an incremental value check. `trio` has five bundle buyers and four separate orders with multiple members. Keep those numbers separate. It qualifies for a paid test on its own evidence. `sunrise` is at cutoff and `fog` is missing from the new catalog.
