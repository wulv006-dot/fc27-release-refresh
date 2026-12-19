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

## Verify

~~~sh
python -B -m unittest discover -s tests -v
~~~

Tests exercise snapshot comparison, identity, expiry, pricing arithmetic, slot matching, small samples and malformed inputs. All fixtures are synthetic.

## Scope and license

An independent planning aid for reviewing a catalog. It does not retrieve live prices, use accounts, simulate purchases or operate a game client. No game artwork or player database is included. This project has no affiliation with Electronic Arts.

[MIT License](LICENSE)
