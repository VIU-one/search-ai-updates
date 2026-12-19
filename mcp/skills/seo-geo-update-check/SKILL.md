---
name: seo-geo-update-check
description: Check whether a Google, Bing or AI-assistant update explains a change in traffic, rankings or AI visibility, using the searchVIU Search & AI Updates data. Use when someone asks "was it an update?", "why did our traffic drop on …", or wants to judge a current update.
---

# Check whether an update explains a change

An update that happened at the same time is a candidate, not a cause. Work through the steps and say how sure you are. The tools named here come from the Search & AI Updates MCP server; the skill `seo-geo-updates` explains the fields.

## 1. Pin down the change

Ask for what is missing. Do not guess.

- Metric and source: clicks or impressions (Search Console), sessions (analytics), rankings (rank tracker), citations or mentions in AI answers.
- First day of the change, in the user's time zone. The data is in UTC.
- Scope: whole site or a section, country, language, device, search type (web, Discover, News, images), brand or non-brand queries.
- Size and shape: a step on one day, a slide over weeks, or a recovery.

## 2. Rule out measurement problems first

- Call `search_updates` with `kinds: ["reporting_issue"]` and `from`/`to` around the change. A known Search Console or Bing Webmaster Tools issue can show a drop that does not exist in the search results.
- If the change is in only one report (for example filtered brand queries, Discover, or the generative AI report) and analytics shows no matching loss, say so plainly.

## 3. Find the candidates

- Call `updates_around_date` with the first day of the change, `days_before: 7` and `days_after: 3`. It also returns rollouts that started earlier and were still running.
- Use `current_updates` if the change is happening now.
- Filter by the engine that sends the traffic, and by `country` if the change is in one market. Results include engines that are reached indirectly (Bing reaches DuckDuckGo and Ecosia).

## 4. Match each candidate

- Timing: an effect usually begins after the rollout starts and can build until it ends. A change that began clearly before the start date is unlikely to come from that update.
- Surface: a web search update does not explain a drop that is only in Discover, and the other way round.
- Region and language: check `countries` and `countries_excluded`.
- Vertical: if the entry names verticals, does the site belong to one?
- Weight of evidence: `official` or `confirmed_later` beats `unconfirmed`; `denied` counts against it. Read `impact.score` together with its `confidence` and `basis`. `null` means not rated yet, not "no effect". Follow `see_entry`.
- Call `get_update` for the candidates that fit, to read the sources and the operator's status messages.

## 5. Check the site in the same window

In parallel, list changes on the site that could explain the same pattern: releases or deployments, robots.txt, noindex, canonical or redirect changes, migrations, server errors, removed or rewritten content, and internal linking changes. An update and a site change on the same day are common. Do not blame the update without looking.

## 6. Report

- The candidates in a short list: name, dates (start to end, or "still rolling out"), kind, confirmation, impact with confidence, and a link to the official source.
- A plain verdict for each candidate: likely, possible or unlikely, with the one or two facts that decide it.
- What to check next. For core updates, judge the effect only after the rollout has ended, and compare pages that won and lost, using the operator's own guidance linked in the entry's sources.
- Answer in the user's language. End with the source line from `seo-geo-updates`.
