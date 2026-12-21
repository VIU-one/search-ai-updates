# searchVIU SEO & GEO MCP

Google algorithm updates, Bing and AI search updates since 2003, with impact ratings and sources, for AI assistants. The server is free, read-only and needs no sign-in:

```
https://mcp.searchviu.com/mcp
```

This folder holds everything that belongs to it: the plugin for Claude, Cursor and Antigravity, the two skills and the entry for the official MCP Registry. The server answers from the data in this repository. Its own code is not public.

About the server: [searchviu.com/en/seo-geo-mcp](https://www.searchviu.com/en/seo-geo-mcp/) ([Deutsch](https://www.searchviu.com/de/seo-geo-mcp/)). Privacy: [privacy policy, section on the MCP server](https://www.searchviu.com/en/privacy/#seo-geo-mcp).

## Install

**Claude plugin** (server and both skills in one step). In Claude Code:

```
/plugin install searchviu-seo-geo --marketplace VIU-one/search-ai-updates
```

On older versions: `/plugin marketplace add VIU-one/search-ai-updates`, then `/plugin install searchviu-seo-geo@searchviu`. In the Claude apps, add the marketplace `VIU-one/search-ai-updates` under Customize › Plugins.

**Only the server**, in any MCP client that supports remote servers (Streamable HTTP). In Claude Code:

```bash
claude mcp add --transport http searchviu-seo-geo https://mcp.searchviu.com/mcp
```

## What it offers

| | |
|---|---|
| Tools | `updates_around_date` (what happened around a date, including rollouts that started earlier), `current_updates` (what is rolling out or announced now), `search_updates` (filter by engine, kind, type, surface, period, impact, country and text), `get_update` (one entry with all sources) |
| Prompts | `check-traffic-drop`, `update-review` |
| Resources | taxonomy, editorial rules, license |
| Skills | [`seo-geo-updates`](skills/seo-geo-updates/SKILL.md) (how to read the data) and [`seo-geo-update-check`](skills/seo-geo-update-check/SKILL.md) (does an update explain a change in traffic?). The server also offers them through the MCP Skills extension. |

Try: *"Our organic traffic has dropped by 15% since December 5. Was there a Google update?"* or *"Is a Google update rolling out right now?"*

The server returns verified entries only. It keeps no record of what you ask: it counts calls per tool and client name, without IP addresses or arguments.

## Files

```
.claude-plugin/plugin.json       the Claude plugin (name searchviu-seo-geo)
.claude-plugin/icon.png          its icon
.mcp.json                        the server entry the Claude plugin adds
.cursor-plugin/plugin.json       the same plugin for Cursor
mcp.json                         the server entry for Cursor
.antigravity-plugin/plugin.json  the same plugin for Antigravity
mcp_config.json                  the server entry for Antigravity
assets/logo.png                  the logo for Cursor and Antigravity
skills/                          the two skills (shared by all three)
server.json                      the entry in the official MCP Registry (com.searchviu/seo-geo)
```

The marketplace files are [`../.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json) and [`../.cursor-plugin/marketplace.json`](../.cursor-plugin/marketplace.json), at the repository root, where Claude Code and Cursor look for them.

Data: CC BY 4.0. Plugin files and skills: MIT. Questions and corrections: [GitHub issues](https://github.com/VIU-one/search-ai-updates/issues).
