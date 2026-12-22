# FC 27 Release Refresh

[简体中文](README.zh-CN.md) · [Skill](skills/fc27-release-refresh/SKILL.md) · [Input guide](skills/fc27-release-refresh/references/input.md)

Review an FC 27 content drop with a local catalog snapshot. The tool produces a shortlist and explains which offers need more evidence. You can run it as a standalone Python command or use the included agent skill.

It covers Players, Squad Building Challenges (SBCs), Packs and Bundles. Examples use invented names and fictional credits. The reviewer uses only the Python standard library, makes no network requests and cannot change a store or send messages.

## Run the demo

Use Python 3.10 or newer. From the repository root, run the following single command.

~~~sh
python skills/fc27-release-refresh/scripts/review.py skills/fc27-release-refresh/examples/demo.json --previous skills/fc27-release-refresh/examples/previous.json
~~~

Omit `--previous` for a single snapshot. The report is printed as JSON. Try changing a synthetic example in a private working copy, then run the same command again.

| Example | Finding | Decision to consider |
| --- | --- | --- |
| `spark-reward` | A popular reward is untradeable | Evaluate the challenge and tradeable edition separately |
| `dune-right` | One buyer in two visitors | Gather more evidence before assigning a lead position |
| `bridge` | Basket value rises by 10.50 credits while spread falls by 0.05 | Check the effect on contribution before promoting |
| `crest` | The same alias now points to the next pack round | Evaluate fresh results |

Within each platform and category, the reviewer uses conservative conversion estimates, then buyer counts, to sort comparable offers. Role assignment checks whether a group can occupy distinct lineup slots. [The decision guide](skills/fc27-release-refresh/references/playbook.md) explains how to use the results, including cases where the simple comparison can mislead.

## Use with an agent

Copy the directory [skills/fc27-release-refresh](skills/fc27-release-refresh) into the skills folder used by your agent. The installed folder should contain `SKILL.md` directly. The release ZIP already contains this folder. Check for an existing installation with the same name before copying. Keep the two versions in separate profiles if needed.

Try these prompts.

> Use $fc27-release-refresh for a weekly review of the bundled examples. Which offers changed, which need a check, and what should we test next?

> Use $fc27-release-refresh for a major release. Evaluate all four categories by platform. Explain bundle fit, savings, extra spend and spread. Keep changes in draft.

For your own review, provide local JSON files following the [input contract](skills/fc27-release-refresh/references/input.md). Use stable aliases and aggregate counts. Keep real inputs and generated reports outside the checkout and out of issues, pull requests and examples. A schema check cannot anonymize your data.

## Daily review with community evidence

> Use $fc27-release-refresh for a daily review of Players, SBCs, Packs and Bundles. Compare the strongest alternative with each current choice and explain what to keep, test or revisit.

The same demo prints `same_window_ranks` for the north edition of `cedar-flex`. FUTBIN Popular ranks it fifth and EasySBC Trending ranks it third in the fictional comparison window. FUT.GG, usage ranks, Meta Ratings, SBC votes and formation scores retain their own meanings. The paid order of offers stays independent. See the [daily workflow](skills/fc27-release-refresh/references/playbook.md#daily-review) and [optional inputs](skills/fc27-release-refresh/references/input.md#community-evidence). Existing snapshots still work. No account or network connection is required.

## Shortlist offers for SEO and Ads

Try either of these prompts with the installed skill.

> Use $fc27-release-refresh to prioritize SEO work by edition. Which pages need a refresh, which topics should share a destination, and which opportunities have enough time for a new page?

> Use $fc27-release-refresh to separate paid winners, loss reviews, test candidates and exclusions. For each proposed test, give one angle, the audience, landing check and stopping condition. Keep the account unchanged.

Run these from the repository root to print separate CSV lists. Leave off `--team` and `--format` for a single JSON report with both teams.

~~~sh
python -B skills/fc27-release-refresh/scripts/channels.py skills/fc27-release-refresh/examples/demo.json --signals skills/fc27-release-refresh/examples/signals.json --previous skills/fc27-release-refresh/examples/previous.json --team seo --format csv
python -B skills/fc27-release-refresh/scripts/channels.py skills/fc27-release-refresh/examples/demo.json --signals skills/fc27-release-refresh/examples/signals.json --previous skills/fc27-release-refresh/examples/previous.json --team ads --format csv
~~~

Add `--top 3` to either command for a daily queue. Keep up to three routine picks per platform, team, action group and kind, plus every alert. Ranks come from the full report. Omit the limit for a release audit. Check new and reissued offers separately.

For bundles, optional `member_orders` counts distinct paid orders for at least two different members bought separately in the same platform and window, excluding orders for the bundle. This can prioritize research when other purchase evidence ties. Keep actual bundle buyers and attributed orders separate.

Check `alerts` first, even for an excluded offer. Filter by platform, action group and offer kind. Use `rank_in_kind` to get the first few in each and check all urgent corrections. In the fictional example, the north edition of `cedar-flex` needs a search refresh and has positive mature paid results. `spark-reward` is useful for a guide. `spark-trade` has spend without a sale. The two offers keep their own evidence.

No channel data yet? Omit `--signals` and its path. Public facts alone produce research leads. The `usage_roles` field highlights paid editions that sustain usage despite an above-median listed price among comparable cards. Omit `--previous` if you only have one catalog. Read the [team guide](skills/fc27-release-refresh/references/channels.md) for the [optional evidence file](skills/fc27-release-refresh/examples/signals.json), minimum runways and how to interpret the queues. These commands do not publish, connect to ad accounts or adjust spend.

## Verify

~~~sh
python -B -m unittest discover -s tests -v
~~~

Tests exercise snapshot comparisons, identity, expiry, pricing, slot matching, channel attribution, evidence gaps, urgent corrections and malformed inputs. All fixtures are synthetic.

## Scope and license

An independent planning aid for reviewing a catalog. It does not retrieve live prices, use accounts, simulate purchases or operate a game client. No game artwork or player database is included. This project has no affiliation with Electronic Arts.

[MIT License](LICENSE)
