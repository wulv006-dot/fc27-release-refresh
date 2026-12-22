# Snapshot format, version 1

[demo.json](../examples/demo.json) is a complete fictional input. [previous.json](../examples/previous.json) covers a smaller earlier catalog. Try both with the command in [SKILL.md](../SKILL.md).

## Boundaries

Use one aggregate snapshot of one catalog at a time. Supply a UTF-8 JSON object up to 8 MiB. Restrict inputs to local regular files under your control. The reviewer reads only the file arguments and prints JSON to standard output. It can echo product aliases. Keep real input and output private, including in chat transcripts and shell history.

Never include names, addresses, credentials, URLs, order records, session material or customer identifiers. Replace source keys with fictional, stable aliases before creating a snapshot. Validation detects malformed inputs. It cannot tell whether a syntactically valid alias is sensitive.

### Top level

| Required field | Definition |
| --- | --- |
| `version` | Integer 1 |
| `as_of` | Observation instant with explicit offset, such as `2032-03-07T12:00:00Z` |
| `unit` | A short identifier for a single reporting unit, such as `credits` |
| `window_hours` | Positive integer width of the measurement period ending at the observation instant |
| `items` | Array of offers. An empty array means no coverage until checked |

Use the same scope, time basis, unit and window width across snapshots. The optional previous snapshot must be older. A missing prior row only means the item was absent from the file. Different traffic sources, partial periods and overlapping windows can invalidate causal comparisons even when the inputs are accepted.

### Common offer fields

| Field | Contract |
| --- | --- |
| `platform`, `id` | Required aliases. The pair must be unique. A new edition needs a distinct ID |
| `kind` | One of `player`, `sbc`, `pack`, `bundle` |
| `starts_at`, `ends_at` | Optional instants. Start is inclusive and end is exclusive. An SBC or pack without an end goes on hold |
| `price`, `cost` | Optional nonnegative decimal strings, up to 10 digits before and two after the decimal point. Use the same basis for both. Missing or null means unknown |
| `buyers`, `visitors` | Optional counts of distinct people for the exact offer in the observed window. Buyers must be a subset of visitors. Use integers from 0 through 10 billion. Omit or use null if unknown |

All aliases start with a lowercase ASCII letter, then up to 47 lowercase letters, digits, hyphens or underscores. Times require seconds and `Z` or a signed hours-and-minutes offset. No fractional seconds. The parser rejects duplicate keys, unrecognized fields, invalid types, inconsistent counts and invalid time windows. A rejected snapshot exits with status 2. Review flags on well-formed rows are normal output.

### Fields by kind

| Kind | Extra fields and identity rules |
| --- | --- |
| Player | Require `person` as a stable athlete alias and `roles` as 1–16 distinct slot aliases. Use `tradeable` as true, false or unknown. Only true can rank. Optional `usage_pct` is a number between 0 and 100 for this specific edition |
| SBC | Give each challenge release its own base ID. An optional variant references that base using `parent`. Do not add buyer counts from different variants. If only set-level unique counts are available, label that scope in the brief and compare like with like |
| Pack | Require a `round` alias. Start a fresh measurement window when the offer renews. Never put last round's buyers on a current round |
| Bundle | Require `members`, a list of 2–11 distinct player IDs on the same platform. Enter the full bundle price and full estimated cost for one basket |

For search and campaign planning, keep measurements in a separate optional [signals file](channels.md). The catalog format stays unchanged. If a challenge is only offered as a package, model that offer as a single SBC with its own ID and end time. Use `parent` only for an optional version sold alongside a valid base. A player bundle always lists its individual player editions.

## Community evidence

Each offer can include a nonempty `community` array. Keep one observation per source and metric for that edition and platform. Use only evidence you are entitled to use. The reviewer reads the supplied observations offline. Keep original source links and any identity mapping separately. The [example](../examples/demo.json) uses fictional values.

| Source | Metric | Offer | Interpretation |
| --- | --- | --- | --- |
| `futbin` | `popular_rank` | Player | Ordinal position on Popular |
| `easysbc` | `trending_rank` | Player or SBC | Position on the matching Trending list |
| `futgg` | `trending_rank` | Player | Independent reference |
| `easysbc` | `usage_rank` | Player | Rank within a cohort and position, with required `scope` |
| `easysbc` | `meta_rating` | Player | Performance rating for a specific card and role |
| `easysbc` | `approval_pct` | SBC | Positive vote percentage, with `sample` for votes if known |
| `easysbc` | `tactic_score` | Bundle | Context for a formation, with required `scope` |

Supply `source`, `metric`, `observed_at` and `value`. The observation time must include an offset and be at or before the snapshot. Ranks are positive integers. Scores and percentages are numbers from 0 through 100. Use `usage_pct` on the item only for an actual usage percentage. Votes, ratings and usage ranks remain separate from purchase counts.

Optional `sample` is a positive integer up to 10 billion. Use aliases for `scope` (population, position or formation) and `window` (the comparison interval). Give EasySBC Trending and FUTBIN Popular the same window alias for a matched pair. Their observation times may differ. This convention makes no claim about either site's refresh rate, formula or exact number of hours. A shared interval applies only to those two ranks. Omit unknown optional fields.

The report retains each observation under `details`. It shows `same_window_ranks` only when both ranks share a nonempty window alias and the same scope, including two omitted scopes. Different windows or scopes stay separate. Changing only community observations leaves eligibility, catalog change status, paid rankings and channel shortlists unchanged.

## Reading a report

Each platform has its own lists keyed by offer type or parent. `details` gives counts, flags, and notes for each ID. The following checks are transparent examples that you can adapt to local evidence.

- `hold` contains offers with a concrete availability, identity, pricing or composition problem. A hold is a review instruction. It does not disable an item.
- `addons` keeps eligible variants next to their base. Inspect the variant's own flags, notes and end time before featuring it. A base cannot itself be another add-on.
- `explore` contains candidates with missing evidence, fewer than two distinct buyers, or an uncertain or non-increasing bundle spread comparison. Its order is alphabetical.
- `ranked` sorts within a platform and kind by the lower end of the two-sided 95% Wilson interval for buyers divided by visitors. Then come buyer count and stable ID for ties. `lower_pct` is reported in percentage points. This conservative descriptive signal can still favor thin samples. It ignores traffic selection, price changes and repeat purchases.

Use `flags` to resolve blocking checks and `notes` to evaluate uncertainty. A missing or zero price and a known nonpositive price minus cost go to review. A missing cost stays null. Zero visitors leaves a conversion rate undefined.

### Bundles

Use consistent, formation-specific slots. For example, two central defenders may both support `centre_left` and `centre_right`. The matcher assigns each player to a different slot, moving flexible players when needed. It rejects two editions of the same person in a single lineup. It cannot verify game rules, positioning or chemistry on its own.

For an eligible composition, inspect the following values in the snapshot unit.

- `single_total` sums all current individual prices. `saving` subtracts the full bundle price from that sum.
- `extra_vs_largest` subtracts the most expensive member's price from the bundle price. A positive result is a possible increase in basket size under that assumption.
- `spread` equals price minus the supplied cost. `spread_vs_largest` compares the bundle spread with the most expensive individual item's spread. For equally priced anchors, the largest known spread is used only when all tied costs are known. Missing cost inputs leave the comparison null.
- `review_by` records the earliest supplied end time among the listed members and the bundle, when present. Recheck if an item changes before then.

A bundle with no saving, no basket increase or no bundle cost is held for review. The comparison models one possible purchase. Actual customers may have bought several items already. A lower checkout rate or extra costs can offset a higher price.

### Changes

With `--previous`, look for `new`, `updated`, `unchanged` or `reissued` in each result. A change of kind, person, SBC parent, pack round or bundle membership marks a reissue. Content edits, shifted eligibility and changes to computed checks count as updates. `missing` lists prior keys absent from the new snapshot. No prior sales are carried forward. The program cannot detect whether the input source already mixed editions or time periods.
