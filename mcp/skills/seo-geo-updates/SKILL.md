---
name: seo-geo-updates
description: How to read the searchVIU Search & AI Updates data (updates in Google, Bing and AI assistants since 2003). Use whenever you work with entries from this dataset or its MCP tools, to interpret kinds, confirmation, rollout status, impact scores, scope and dates correctly and to cite the source.
---

# Reading the Search & AI Updates data

The dataset is a source-backed timeline of updates, incidents and data issues in search engines and AI assistants. Every entry has public sources. The impact score is an editorial estimate, not a measurement.

## One entry, field by field

- `kind`: what happened.
  - `official_update`: the operator announced or confirmed a named update.
  - `official_incident`: the operator acknowledged a crawling, indexing, ranking or serving problem.
  - `reporting_issue`: the operator acknowledged a data problem in a reporting tool (Search Console, Bing Webmaster Tools). Rankings may be fine; the charts are not.
  - `unconfirmed_update`: at least two independent trackers or credible reports show clearly elevated volatility; the operator did not confirm it.
  - `observation`: something smaller, such as one tracker spike, a SERP feature change, a test, or a statement by an employee.
  - `announcement`: a policy, guideline, documentation or product announcement that matters but is not a rollout itself.
- `confirmation`: `official`, `confirmed_later` (the community saw it first), `unconfirmed`, `denied`.
- `rollout_status`: `announced` (not started), `rolling_out`, `completed`, `unknown`. A rollout without a documented end counts as `completed` 90 days after `start`, and `end` stays empty.
- `start`, `end`, `start_time`, `end_time`: UTC. `date_precision` says whether a date is exact (`day`) or only a `month` or `year`; `start` is then the first day of that month or year. Convert to the user's time zone before you compare with their data.
- `announced`: the day a change was announced ahead of its start. While `rollout_status` is `announced`, `start` is `null`: nothing has started, so it cannot explain a change in the past.
- `id`: `<date>-<slug>`. For an update that was announced ahead of its release, the id keeps the date of the announcement, and `start` is the release day.
- `engines`: the engines directly affected. `engines_indirect`: engines that use the affected index or model, for example Bing changes reach DuckDuckGo and Ecosia.
- `scope.surfaces`: where it applies (web search, Discover, AI Overviews, AI Mode, AI assistant answers, Search Console and others).
- `scope.verticals`: `all` means broad. Specific verticals appear only when the operator or several sources name them.
- `countries`: `global`, a list of country codes, or empty for some entries before 2016. An entry applies to a country if `countries` is `global` or contains it, and `countries_excluded` does not contain it. A launch in one country (often the US first) is recorded when it starts.
- `update_types`: core, spam, reviews, model release, retrieval or index change, citation behaviour, crawlers and bots, market launch and more. The taxonomy has all keys with English and German labels.
- `review.status`: `verified` by the maintainers, or `community` (merged automatically, not checked yet).

## Impact

- `impact.score` from 0 to 5:
  - 0: no noticeable effect
  - 1: minor (isolated reports)
  - 2: moderate (several trackers elevated)
  - 3: significant (broad volatility, clear winners and losers)
  - 4: major (high readings on nearly all trackers, wide coverage)
  - 5: extreme (historic, reshaped whole niches)
- `impact.score` of `null` means not rated yet, usually because a rollout is still running. Never read `null` as 0.
- `impact.see_entry`: the effect is rated on another entry, so it is not counted twice. Use that entry's score.
- `impact.basis`: `ranking_volatility` (rank trackers), `ai_visibility` (AI visibility tools), `referral_traffic` (click and referral studies), `reporting_only` (data issues), `availability` (outages), `editorial` (judgement without measurements).
- `impact.confidence`: `high` (several trackers and studies agree), `medium` (a few sources), `low` (older or poorly documented).
- `impact.affected_verticals`: where the strongest movement was reported. `impact.notes`: one or two sentences that explain the score.
- The score describes the market, not a single website. A site can lose a lot in a 2 and nothing in a 4.

## Sources

- `sources[]` has a `type` each: `official` (the operator's own pages and accounts), `operator_rep` (statements by employees), `news`, `tool` (trackers and visibility tools), `study`, `community` and `contributor`. Link the official source when you name an update.
- `status_updates[]`: the operator's own status messages with time stamps, for example from the Google Search Status Dashboard.

## With the MCP server

- `updates_around_date`: what happened around a date, including rollouts that started earlier and were still running.
- `current_updates`: what is rolling out or announced now, and what started or ended recently.
- `search_updates`: filter by engine, kind, update type, surface, period, impact, country and text.
- `get_update`: one entry with all sources and status messages.

The server returns verified entries only.

## Citing

The data is licensed CC BY 4.0. Name the source when you show or use it:

"Source: searchVIU Search & AI Updates – https://www.searchviu.com/en/search-ai-updates/ (CC BY 4.0)"

If you filtered or summarised, write "based on". The German page is https://www.searchviu.com/de/search-ai-updates/. A single entry is at the page address plus `#` and its id.
