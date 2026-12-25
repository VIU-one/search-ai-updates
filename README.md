# Search & AI Updates

A maintained, source-backed timeline of **updates in search engines and AI assistants**: Google, Bing, ChatGPT, Gemini, Perplexity, Copilot, Claude and more. It covers official updates, acknowledged incidents, Search Console/Bing Webmaster Tools data anomalies, model and retrieval changes in AI assistants, unconfirmed volatility and smaller observations. Every entry has a classification, an impact estimate and public sources, in English and German.

**Browse all updates on the website: [searchviu.com/en/search-ai-updates](https://www.searchviu.com/en/search-ai-updates/)**

Maintained by [searchVIU](https://www.searchviu.com/). Free to use under **CC BY 4.0**. [Contributions welcome](CONTRIBUTING.md).

## Use the data

| Feed | Folder | Content |
|---|---|---|
| All | [`dist/`](dist/) | everything |
| Google | [`dist/google/`](dist/google/) | Google Search incl. AI Overviews/AI Mode, Gemini |
| Bing | [`dist/bing/`](dist/bing/) | Bing, Copilot and Bing-powered engines |
| AI | [`dist/ai/`](dist/ai/) | AI assistants and AI search features of all engines |

Each folder contains:

- `updates.json`: full detail, newest first
- `timeline.json`: compact, for chart overlays
- `updates.csv`: for spreadsheets

[`dist/taxonomy.json`](dist/taxonomy.json) has all categories with English/German labels.

Raw URL example: `https://raw.githubusercontent.com/VIU-one/search-ai-updates/main/dist/updates.json`

Every entry can be filtered by:

- **engine:** directly affected engines, plus indirectly affected ones (e.g. Bing → DuckDuckGo, Ecosia)
- **kind:** official update · official incident · reporting issue · unconfirmed update · observation · announcement
- **confirmation:** official · confirmed later · unconfirmed · denied
- **update type:** core, spam, helpful content, reviews, model release, retrieval/index, citations, crawlers & bots, market launch, …
- **surface:** web search, Discover, AI Overviews, AI Mode, AI assistant answers, Search Console, Bing Webmaster Tools, …
- **vertical:** all sites, health, finance, e-commerce, affiliate, news publishers, local, …
- **country:** `global` or country codes (`US`, `DE`, …) and the groups `EU`/`EEA`; the feeds add `countries` and `countries_excluded` with the groups expanded
- **impact:** editorial estimate 0–5 with confidence, basis (rank trackers, AI visibility, referral traffic, …) and rationale
- **dates:** start/end (UTC), duration, rollout status. Changes that are announced but have not started have `start: null` and the day of the announcement in `announced`; `year`, `month` and the sort order then follow `announced`
- **review status:** verified by maintainers or community submission

## Use it in AI assistants (MCP server)

The data is also available as a free, read-only MCP server, the **searchVIU SEO & GEO MCP**. It needs no sign-in:

```
https://mcp.searchviu.com/mcp
```

As a Claude plugin, with the server and two skills, in Claude Code:

```
/plugin install searchviu-seo-geo --marketplace VIU-one/search-ai-updates
```

Other clients, the tools, the skills and all files: [`mcp/`](mcp/). About the server: [searchviu.com/en/seo-geo-mcp](https://www.searchviu.com/en/seo-geo-mcp/).

## License

- **Data** (`data/`, `dist/`, `schema/`): [CC BY 4.0](LICENSE-DATA.md). Use it for anything, including commercially, as long as you credit the source:
  > Source: searchVIU Search & AI Updates – https://www.searchviu.com/en/search-ai-updates/ (CC BY 4.0)
- **Code, skills and plugin files** (`scripts/`, `.github/`, `mcp/`, `.claude-plugin/`): [MIT](LICENSE)

## Repository layout

```
data/entries/YYYY/MM/<id>.json   one file per entry (the source of truth)
schema/entry.schema.json         entry format (JSON Schema)
schema/taxonomy.json             engines + categories; extend here
schema/feeds.json                which entries go into which dist/ feed
schema/source-domains.json       domains community PRs may link without review
scripts/build.py                 validate + generate dist/
scripts/pr_guard.py              auto-merge policy for community PRs
docs/EDITORIAL.md                how to classify, rate and source entries
mcp/                             MCP server: Claude plugin, skills, registry entry
.claude-plugin/marketplace.json  plugin marketplace (points to mcp/)
```

## Building locally

```bash
python3 scripts/build.py --check   # validate
python3 scripts/build.py           # regenerate dist/
```

Python 3.9+ and the standard library are all you need.
