# Editorial guidelines

These rules apply to everyone who adds or changes entries: maintainers, external contributors and Claude.
The schema is in [`schema/entry.schema.json`](../schema/entry.schema.json), the allowed category values in [`schema/taxonomy.json`](../schema/taxonomy.json).

## 1. One entry per event

- One file per entry: `data/entries/YYYY/MM/<id>.json`, where `id` = `<start date>-<slug>`, e.g. `2024-03-05-march-2024-core-update`. Exception: a change that is announced ahead of its start uses the date of the announcement in its id (and folder) and keeps it. Ids never change once published.
- Slugs are lowercase, use hyphens, and are short (max ~6 words): `2024-01-31-indexing-issue`, not a full sentence.
- An update and the volatility around it are **one** entry. A *separate* entry is only justified for a distinct event (e.g. a second spike two weeks after a core update finished, or a Google-confirmed bug during a rollout). Link the two via `related`.
- Never delete entries. If an observation turns out to be wrong, set `confirmation: "denied"` (Google denied it) or lower the impact, and explain why in `impact.notes`.

## 2. Engines

`engines` lists the engine(s) **directly** affected, main one first. The allowed values are in `taxonomy.engine`:

- **Search engines:** google, bing, ecosia, duckduckgo, yahoo, startpage, qwant, brave
- **AI assistants and answer engines:** chatgpt, gemini, perplexity, copilot, claude, le_chat, meta_ai, grok, deepseek

Rules:

- Google AI Overviews and AI Mode are `google`, with the surface `ai_overviews`/`ai_mode`. The Gemini app is `gemini`.
- Don't list engines that are only *powered by* the affected one (e.g. DuckDuckGo for a Bing change). The build derives them as `engines_indirect` from `taxonomy.engine.*.powered_by`. Only add a `powered_by` dependency with a source.
- One event affecting several engines on its own (e.g. a model released in ChatGPT and Copilot at the same time) is **one** entry with several engines.
- **New engine:** add it to `taxonomy.engine` with group, operator, `official_domains` and `official_accounts`.
- **Relevance:** we cover engines that matter for visibility and traffic in Germany/Europe and globally. We don't cover regional engines without relevance there (e.g. Baidu, Naver).
- **Markets:** a change is relevant even if it starts in only some countries (often the US first). Record it when it starts, with `scope.regions`. When it later reaches more countries, add them to `scope.regions` of the same entry and name the dates in the summary. Only the launch in Germany/EU gets its own `market_launch` entry, linked via `related`. "Not available in Germany yet" is never a reason to skip.

### Countries and regions (`scope.regions`)

Every new entry states where the change applies, so the data can be filtered by country:

- `"regions": "global"` if the operator names no restriction or says "all countries/markets".
- Otherwise a list of ISO 3166-1 alpha-2 codes, e.g. `["US"]`, `["US", "CA", "AU"]`. Use `GB` for the United Kingdom, not `UK`. The groups `EU` and `EEA` from `taxonomy.region_group` can be used instead of listing their members.
- `"regions_excluded"` for "everywhere except …", e.g. `"regions": "global", "regions_excluded": ["EEA", "GB", "CH"]`. Omit it otherwise.
- Take the countries from the operator's own statement (release notes, help pages, blog). If it says only "starting in the U.S.", use `["US"]` and extend the list when it expands (Germany/EU: separate `market_launch` entry).
- `scope.languages` works the same way with ISO 639-1 codes (`["en"]`) when the operator limits the change to languages.

The feeds add `countries` (`"global"` or the expanded list of country codes) and `countries_excluded`. An entry applies to country X if `countries` is `"global"` or contains X, and X is not in `countries_excluded`. Some old entries (before 2016) have no regions yet; their `countries` is `null`.

### What counts as an update for AI engines

| Event | `kind` | typical `update_types` |
|---|---|---|
| New default model / model generally available in the consumer product | `official_update` | `model_release` |
| Search/retrieval change (new index, new search partner, browsing on by default) | `official_update` | `retrieval_source` |
| Changes in how sources are cited/linked | `official_update` or `observation` | `citation_behavior` |
| New or changed crawler / user agent / robots.txt rules | `announcement` | `crawler_bots` |
| Feature launch relevant for visibility (shopping, AI browser, search in free tier …) | `official_update` | `product_launch` |
| Launch in Germany/EU (often months later) | `official_update` | `market_launch` (with `scope.regions`) |
| Ads in answers | `announcement`/`official_update` | `ads_monetization` |
| Major outage of the consumer product (several hours, global) | `official_incident` | `serving` |

**Not relevant:** API-only changes, developer tools (Codex, Claude Code …), billing, login problems and short or partial outages. Model releases count only if they change the consumer product's answers.

## 3. Classification

| `kind` | Use when |
|---|---|
| `official_update` | Google announced/confirmed a named update (dashboard, Search Central blog, Search Liaison, docs). |
| `official_incident` | Google acknowledged a crawling, indexing, ranking or serving problem. |
| `reporting_issue` | Google acknowledged a Search Console data anomaly. Rankings may be fine, but the charts aren't. |
| `unconfirmed_update` | **At least two independent** trackers or credible industry reports show clearly elevated volatility, and Google did not confirm it. |
| `observation` | Anything smaller: a single tracker spike, a SERP feature change, a test, a bug in one surface, a statement by a Googler about ranking behaviour. |
| `announcement` | A policy, guideline, documentation or product announcement that matters for rankings but is not a rollout in itself. |

`confirmation`: `official` · `confirmed_later` (community saw it first, Google confirmed later) · `unconfirmed` · `denied`.

`rollout_status`: `announced` (not started yet) · `rolling_out` (started, not finished) · `completed` · `unknown`.

- An `announcement` stays `announced` only while the announced change has not started. Once it has (or if it applies right away, like new documentation), it is `completed`; if the change has its own entry, link both via `related`.
- While an entry is `announced`, `start` is `null` and the field `announced` holds the day of the announcement (required). When the change starts, fill in `start` and keep `announced`. If it has already started for some sites, users or providers, it is `rolling_out`, not `announced`.
- A rollout without a documented end becomes `completed` 90 days after `start`, unless a source says it is still rolling out. `end` then stays empty. Later expansions to more countries extend the entry (see §2) without reopening it. The build lists entries that are `rolling_out` for more than 90 days.

`update_types`, `scope.surfaces`, `scope.verticals`: pick from the taxonomy. `verticals: ["all"]` means the update is broad. List specific verticals only when Google says it targets them (e.g. product reviews) or several sources report them.

**Need a new category?** Add the key to `schema/taxonomy.json` in the same PR, with `en`/`de` labels, and explain why. Never rename or remove existing keys.

## 4. Impact estimate (`impact`)

`impact.score` is **our own editorial estimate** of how strongly the event changed visibility or traffic, on a scale of 0–5. `impact.basis` says what it is based on:

- `ranking_volatility`: rank trackers (search engines)
- `ai_visibility`: AI visibility tools such as Peec AI, Profound, Otterly, SISTRIX AI
- `referral_traffic`: click and referral studies
- `reporting_only`: data issues
- `availability`: outages
- `editorial`: our judgement without measurements

The score scale:

| Score | Meaning | Typical evidence |
|---|---|---|
| 0 | no noticeable effect | trackers flat, Google itself says "minor" |
| 1 | minor | isolated reports, one tracker slightly elevated |
| 2 | moderate | several trackers elevated, mixed community reports |
| 3 | significant | broad volatility, many reports, clear winners/losers |
| 4 | major | high readings across nearly all trackers, widespread industry coverage, many case studies |
| 5 | extreme | historic: reshaped whole niches (e.g. Panda 2011, Penguin 2012, Sep 2023 HCU, March 2024 core, AI Overviews launch) |

For AI engines, read "trackers" as AI visibility tools and referral traffic studies. A new ChatGPT default model with clearly changed citation patterns might be a 3, while a minor UI change is a 0–1.

- `confidence`: `high` when several trackers and studies agree, `medium` with a few sources, `low` for older or poorly documented events.
- `notes.en` / `notes.de`: 1–2 sentences explaining the score, in our own words.
- `affected_verticals`: where the strongest movement was reported.
- `tracker_readings` (optional): individual public readings as facts with a link, e.g. `{"tracker": "Semrush Sensor", "date": "2024-03-08", "value": 9.4, "scale": "0-10", "source_url": "…"}`. Only cite single readings mentioned in articles or on public pages. **Never bulk-copy a tracker's data series.**
- Unknown? Use `score: null`. That is better than guessing.
- `see_entry`: if the effect of this event is measured and rated on another entry, keep `score: null` and put that entry's id here; it must also be in `related`. Examples: a structural change announced together with a core update, or studies that measure the effect of a launch. Readers then see where the effect is rated, and it is not counted twice. The other entry must have its own rating, not another `see_entry`.

## 5. Sources and copyright (important)

Every entry needs at least one source. Official entries (`official_update`, `official_incident`, `reporting_issue`) need at least one source of type `official` or `operator_rep`.

- `official`: only URLs and accounts of the **operator of one of the entry's engines**, as listed in `taxonomy.engine.*.official_domains`/`official_accounts`. Examples: google.com, @searchliaison, blogs.bing.com, openai.com, help.openai.com, anthropic.com, perplexity.ai.
- `operator_rep`: statements by individual employees, e.g. Matt Cutts' blog, John Mueller on X, an OpenAI employee on X, or quotes in articles.

The build checks this.

**Allowed:**
- Taking **facts** (dates, names, durations, "Google said X", "tracker Y showed a peak") from any public source, with a link to it. Facts are not protected by copyright.
- Short **verbatim quotes** in `sources[].quote`: max 300 characters, max 1–2 sentences, always attributed (citation right, § 51 UrhG / fair use).
- Official Google status texts in `status_updates`: these are short factual notices.

**Not allowed:**
- Copying or closely paraphrasing article text. `summary` and `impact.notes` must be **our own words**.
- Bulk-copying data from trackers, tools or databases, e.g. a tool's complete volatility history or another update list. This also applies to the DemandSphere tracker (CC BY-NC) and to tools' APIs and exports.
- Content behind a login or paywall, and private communications.
- Screenshots or images from third parties.

**Preferred sources** (in this order):

1. The operator: status pages, official blogs, release notes, help-center changelogs, official accounts.
2. Industry news: Search Engine Roundtable, Search Engine Land, Search Engine Journal, SISTRIX, SEO Südwest, Abondance (FR), Marketing4eCommerce (ES), The Verge, TechCrunch, heise …
3. Public tracker and AI visibility pages.
4. Studies.
5. Community.

Set `accessed` to the date you checked the source. For older sources, add an `archive_url` (web.archive.org) if you have one.

## 6. Writing style

- `name`: the operator's exact name for official updates ("March 2024 core update"). Otherwise, use a descriptive English name that starts with the engine where it helps: "ChatGPT search available to all users", "Unconfirmed ranking volatility (mid-January 2025)".
- `summary.en` + `summary.de`: 1–3 factual sentences covering what it was, what it targeted, and anything special. No marketing language. German: use normal German SEO terms ("Core Update", "Rollout").
- If you wrote one language and machine-translated the other, set `meta.translated` to the translated language (`"de"` or `"en"`). A reviewer can then polish it.
- Dates are UTC. Use `date_precision: "month"` or `"year"` if the exact day is unknown. In that case, `start` is the first day of the month or year.

## 7. Review status

- `review.status: "verified"` is set only by maintainers (searchVIU).
- Community PRs use `review.status: "community"`. They are merged automatically if all checks pass (see [CONTRIBUTING.md](../CONTRIBUTING.md)) and shown as "not yet verified" until a maintainer checks them.
