#!/usr/bin/env python3
"""Validate all entries and build the aggregated files in dist/.

Usage:
    python3 scripts/build.py           # validate + write dist/
    python3 scripts/build.py --check   # validate only (CI), exit 1 on errors

Standard library only. Each entry lives in data/entries/YYYY/MM/<id>.json.
Feeds (dist/<feed>/…) are defined in schema/feeds.json.
"""
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
ENTRIES = ROOT / "data" / "entries"
DIST = ROOT / "dist"
TAXONOMY = json.loads((ROOT / "schema" / "taxonomy.json").read_text())
FEEDS = {k: v for k, v in json.loads((ROOT / "schema" / "feeds.json").read_text()).items() if not k.startswith("$")}
LICENSE_ID = "CC-BY-4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
REPO_URL = "https://github.com/VIU-one/search-ai-updates"

TOP_KEYS = {
    "id", "kind", "engines", "confirmation", "name", "aka", "summary", "update_types", "systems",
    "announced", "start", "end", "start_time", "end_time", "date_precision", "rollout_status", "scope",
    "impact", "sources", "status_incident", "status_updates", "related", "tags", "review", "meta",
}
REQUIRED = ["id", "kind", "engines", "confirmation", "name", "summary", "update_types", "start",
            "rollout_status", "scope", "impact", "sources", "review", "meta"]
SOURCE_KEYS = {"url", "publisher", "title", "type", "published", "accessed", "archive_url", "quote"}
OFFICIAL_KINDS = ("official_update", "official_incident", "reporting_issue")
SOCIAL_HOSTS = ("x.com", "twitter.com", "bsky.app", "linkedin.com", "youtube.com", "threads.net")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+$")
MAX_QUOTE = 300
ENGINES = TAXONOMY["engine"]
SCOPE_KEYS = {"surfaces", "verticals", "languages", "regions", "regions_excluded", "share_of_queries"}
LANG_RE = re.compile(r"^[a-z]{2}$")
# ISO 3166-1 alpha-2
ISO_COUNTRIES = set("""
AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ
CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR
GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP
KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS
MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS
RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW
TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW
""".split())
REGION_GROUPS = {k: v for k, v in TAXONOMY.get("region_group", {}).items() if not k.startswith("$")}
# scope.regions is required for entries created from this date; older entries are being backfilled.
REGIONS_REQUIRED_FROM = "2026-12-15"


def is_official_url(url, engines):
    """'official' sources must be owned by the operator of one of the entry's engines:
    its domains or official social accounts. Statements by individual employees are 'operator_rep'."""
    u = urlparse(url)
    host = (u.hostname or "").lower().removeprefix("www.")
    parts = [p for p in u.path.lower().split("/") if p]
    for key in engines:
        eng = ENGINES.get(key, {})
        if any(host == d or host.endswith("." + d) for d in eng.get("official_domains", [])):
            return True
        if host in SOCIAL_HOSTS and parts:
            account = parts[1] if parts[0] in ("profile", "company", "in", "c") and len(parts) > 1 else parts[0]
            if account.lstrip("@") in eng.get("official_accounts", []):
                return True
    return False


def is_date(v):
    if not isinstance(v, str) or not DATE_RE.match(v):
        return False
    try:
        dt.date.fromisoformat(v)
        return True
    except ValueError:
        return False


def sort_day(entry):
    """The day an entry is sorted by: its start, or the announcement while it has not started."""
    return entry.get("start") or entry.get("announced")


def validate(entry, path):
    errs = []
    e = lambda msg: errs.append(f"{path.relative_to(ROOT)}: {msg}")

    if not isinstance(entry, dict):
        return [f"{path.relative_to(ROOT)}: entry must be a JSON object"]
    for k in REQUIRED:
        if k not in entry:
            e(f"missing required field '{k}'")
    for k in entry:
        if k not in TOP_KEYS:
            e(f"unknown field '{k}' (typo? new fields must be added to schema + build.py)")
    if errs:
        return errs

    if not ID_RE.match(entry["id"]):
        e(f"id '{entry['id']}' must look like YYYY-MM-DD-slug")
    if path.stem != entry["id"]:
        e(f"file name must equal id '{entry['id']}.json'")
    not_started = entry["rollout_status"] == "announced"
    if "announced" in entry and not is_date(entry["announced"]):
        e("announced must be YYYY-MM-DD")
    elif not_started and "announced" not in entry:
        e("rollout_status 'announced' requires the field announced (day of the announcement)")
    elif not_started and (entry["start"] is not None or entry.get("start_time") or entry.get("end") or entry.get("end_time")):
        e("rollout_status 'announced' means not started: start must be null, without start_time, end or end_time")
    elif not not_started and not is_date(entry["start"]):
        e("start must be YYYY-MM-DD (null only with rollout_status 'announced')")
    elif entry["start"] and entry.get("announced", "") > entry["start"]:
        e("announced is after start")
    else:
        id_day = entry["id"][:10]
        # Changes announced ahead of their start keep the date of the announcement in their id.
        if id_day not in (entry["start"], entry.get("announced")):
            e("id must start with the start date (announced ahead of the start: the date in announced)")
        y, m = id_day[:4], id_day[5:7]
        if path.parent.name != m or path.parent.parent.name != y:
            e(f"file must be in data/entries/{y}/{m}/")
    if entry.get("end") is not None:
        if not is_date(entry["end"]):
            e("end must be YYYY-MM-DD or null")
        elif is_date(entry["start"]) and entry["end"] < entry["start"]:
            e("end is before start")

    def check_enum(value, vocab, field):
        if not isinstance(value, str) or value.startswith("$") or value not in TAXONOMY[vocab]:
            e(f"{field}: '{value}' not in taxonomy.{vocab}")

    if not entry["engines"]:
        e("engines must not be empty")
    for en in entry["engines"]:
        check_enum(en, "engine", "engines")
    check_enum(entry["kind"], "kind", "kind")
    check_enum(entry["confirmation"], "confirmation", "confirmation")
    check_enum(entry["rollout_status"], "rollout_status", "rollout_status")
    if entry["kind"] in OFFICIAL_KINDS and entry["confirmation"] not in ("official", "confirmed_later"):
        e(f"kind {entry['kind']} requires confirmation official/confirmed_later")
    if not entry["update_types"]:
        e("update_types must not be empty")
    for t in entry["update_types"]:
        check_enum(t, "update_type", "update_types")

    s = entry["summary"]
    for lang in ("en", "de"):
        if not isinstance(s, dict) or not s.get(lang, "").strip():
            e(f"summary.{lang} missing")

    scope = entry["scope"]
    for k in scope:
        if k not in SCOPE_KEYS:
            e(f"scope: unknown field '{k}'")
    for key, vocab in (("surfaces", "surface"), ("verticals", "vertical")):
        vals = scope.get(key) or []
        if not vals:
            e(f"scope.{key} must not be empty")
        for v in vals:
            check_enum(v, vocab, f"scope.{key}")
    langs = scope.get("languages")
    if langs is not None and langs != "all" and not (
        isinstance(langs, list) and langs and all(isinstance(x, str) and LANG_RE.match(x) for x in langs)
    ):
        e("scope.languages must be 'all' or a list of ISO 639-1 codes, e.g. ['en']")

    def check_regions(codes, field):
        if not isinstance(codes, list) or not codes:
            e(f"{field} must be a non-empty list of codes")
            return
        for c in codes:
            if c not in ISO_COUNTRIES and c not in REGION_GROUPS:
                hint = " (use GB)" if c == "UK" else ""
                e(f"{field}: '{c}' is neither an ISO 3166-1 alpha-2 code nor in taxonomy.region_group{hint}")

    regions = scope.get("regions")
    if regions is None:
        if str(entry["meta"].get("created", "")) >= REGIONS_REQUIRED_FROM:
            e("scope.regions missing: 'global' or country codes / region groups, e.g. ['US']")
    elif regions != "global":
        check_regions(regions, "scope.regions")
    excluded = scope.get("regions_excluded")
    if excluded is not None:
        check_regions(excluded, "scope.regions_excluded")
        if isinstance(regions, list) and isinstance(excluded, list) and set(regions) & set(excluded):
            e("scope.regions and scope.regions_excluded overlap")

    imp = entry["impact"]
    score = imp.get("score")
    if score is not None and (not isinstance(score, int) or not 0 <= score <= 5):
        e("impact.score must be integer 0-5 or null")
    check_enum(imp.get("confidence"), "confidence", "impact.confidence")
    check_enum(imp.get("basis"), "impact_basis", "impact.basis")
    for v in imp.get("affected_verticals", []):
        check_enum(v, "vertical", "impact.affected_verticals")
    for r in imp.get("tracker_readings", []):
        if not r.get("source_url", "").startswith("http"):
            e("impact.tracker_readings need a source_url")
    see = imp.get("see_entry")
    if see is not None:
        if score is not None:
            e("impact.see_entry only with score null (the effect is rated on the other entry)")
        if see not in entry.get("related", []):
            e("impact.see_entry must also be listed in related")

    if not entry["sources"]:
        e("at least one source is required")
    for i, src in enumerate(entry["sources"]):
        for k in src:
            if k not in SOURCE_KEYS:
                e(f"sources[{i}]: unknown field '{k}'")
        if not str(src.get("url", "")).startswith("http"):
            e(f"sources[{i}].url must be an http(s) URL")
        if not src.get("publisher"):
            e(f"sources[{i}].publisher missing")
        check_enum(src.get("type"), "source_type", f"sources[{i}].type")
        if src.get("type") == "official" and not is_official_url(str(src.get("url", "")), entry["engines"]):
            e(f"sources[{i}]: type 'official' only for URLs/accounts of the engine operator "
              f"(taxonomy.engine.*.official_domains) — use 'operator_rep' for employees, 'news' for press")
        if len(src.get("quote", "")) > MAX_QUOTE:
            e(f"sources[{i}].quote longer than {MAX_QUOTE} chars — summarise in own words instead")
    if entry["kind"] in OFFICIAL_KINDS and not any(
        s.get("type") in ("official", "operator_rep") for s in entry["sources"]
    ):
        e(f"kind {entry['kind']} needs at least one source of type 'official' or 'operator_rep'")

    inc = entry.get("status_incident")
    if inc is not None and not (isinstance(inc, dict) and inc.get("provider") and inc.get("id")):
        e("status_incident needs provider and id")

    check_enum(entry["review"].get("status"), "review_status", "review.status")
    for k in ("created", "updated"):
        if not is_date(entry["meta"].get(k)):
            e(f"meta.{k} must be YYYY-MM-DD")
    if entry["meta"].get("translated") not in (None, "en", "de"):
        e("meta.translated must be 'en', 'de' or absent")
    return errs


def load():
    entries, errors = [], []
    for path in sorted(ENTRIES.rglob("*.json")):
        try:
            entry = json.loads(path.read_text())
        except json.JSONDecodeError as ex:
            errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {ex}")
            continue
        errors += validate(entry, path)
        entries.append(entry)
    if errors:
        return entries, errors

    ids = {}
    for en in entries:
        if en["id"] in ids:
            errors.append(f"duplicate id {en['id']}")
        ids[en["id"]] = en
    incidents = {}
    for en in entries:
        inc = en.get("status_incident")
        if inc:
            key = (inc["provider"], inc["id"])
            if key in incidents:
                errors.append(f"status incident {key} used by {incidents[key]} and {en['id']}")
            incidents[key] = en["id"]
        for rel in en.get("related", []):
            if rel not in ids:
                errors.append(f"{en['id']}: related id '{rel}' does not exist")
        see = en.get("impact", {}).get("see_entry")
        if see in ids and ids[see]["impact"].get("see_entry"):
            errors.append(f"{en['id']}: impact.see_entry '{see}' points to an entry that itself uses see_entry")
    return entries, errors


def indirect_engines(engines):
    """Engines that are powered by one of the given engines (e.g. bing -> duckduckgo, ecosia …)."""
    return sorted(k for k, v in ENGINES.items() if set(v.get("powered_by", [])) & set(engines) and k not in engines)


def expand_regions(codes):
    """Region groups (EU, EEA …) -> member countries."""
    out = set()
    for c in codes or []:
        out |= set(REGION_GROUPS[c]["members"]) if c in REGION_GROUPS else {c}
    return out


def countries(scope):
    """countries: 'global', a sorted list of ISO codes, or None (not yet recorded).
    countries_excluded: ISO codes where the change is explicitly not available.
    An entry applies to country X if countries is 'global' or contains X, and X is not in countries_excluded."""
    regions = scope.get("regions")
    excluded = expand_regions(scope.get("regions_excluded"))
    if regions is None or regions == "global":
        return regions, sorted(excluded)
    return sorted(expand_regions(regions) - excluded), sorted(excluded)


def enrich(entry):
    out = dict(entry)
    out.setdefault("announced", None)
    start = dt.date.fromisoformat(sort_day(entry))
    end = dt.date.fromisoformat(entry["end"]) if entry.get("end") else None
    out["countries"], out["countries_excluded"] = countries(entry["scope"])
    out["engines_indirect"] = indirect_engines(entry["engines"])
    out["engine_groups"] = sorted({ENGINES[e]["group"] for e in entry["engines"]})
    out["year"] = start.year
    out["month"] = start.month
    out["duration_days"] = (end - start).days + 1 if end else None
    out["primary_source"] = next(
        (s["url"] for s in entry["sources"] if s["type"] == "official"), entry["sources"][0]["url"]
    )
    out.pop("meta", None)
    out["created"] = entry["meta"]["created"]
    out["updated"] = entry["meta"]["updated"]
    return out


def in_feed(row, rules):
    if rules.get("all"):
        return True
    return bool(
        set(rules.get("engines", [])) & set(row["engines"])
        or set(rules.get("engine_groups", [])) & set(row["engine_groups"])
        or set(rules.get("surfaces", [])) & set(row["scope"]["surfaces"])
        or set(rules.get("update_types", [])) & set(row["update_types"])
    )


def write_feed(directory, feed, rows, stamp):
    header = {
        "dataset": feed["title"],
        "publisher": "searchVIU",
        "url": feed["url"],
        "repository": REPO_URL,
        "license": LICENSE_ID,
        "license_url": LICENSE_URL,
        "attribution": f"Source: {feed['title']} – {feed['url']} (CC BY 4.0)",
        "data_updated": stamp,
        "taxonomy_version": TAXONOMY["version"],
        "count": len(rows),
    }
    directory.mkdir(parents=True, exist_ok=True)
    dump = lambda name, obj: (directory / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")
    dump("updates.json", {**header, "entries": rows})
    dump("timeline.json", {**header, "entries": [{
        "id": r["id"], "kind": r["kind"], "engines": r["engines"], "engines_indirect": r["engines_indirect"],
        "confirmation": r["confirmation"], "name": r["name"],
        "types": r["update_types"], "announced": r["announced"], "start": r["start"], "end": r.get("end"),
        "start_time": r.get("start_time"), "end_time": r.get("end_time"),
        "impact": r["impact"]["score"], "impact_basis": r["impact"]["basis"],
        "impact_see_entry": r["impact"].get("see_entry"), "verticals": r["scope"]["verticals"],
        "surfaces": r["scope"]["surfaces"], "countries": r["countries"],
        "countries_excluded": r["countries_excluded"], "review": r["review"]["status"], "url": r["primary_source"],
    } for r in rows]})

    cols = ["id", "engines", "engines_indirect", "kind", "confirmation", "name", "start", "end", "duration_days",
            "rollout_status", "update_types", "surfaces", "verticals", "languages", "regions", "regions_excluded",
            "impact_score",
            "impact_confidence", "impact_basis", "affected_verticals", "summary_en", "summary_de",
            "primary_source", "source_count", "status_incident", "review_status", "updated", "impact_see_entry", "announced"]
    join = lambda v: v if isinstance(v, str) else "|".join(v or [])
    with open(directory / "updates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            sc, imp, inc = r["scope"], r["impact"], r.get("status_incident")
            w.writerow([
                r["id"], join(r["engines"]), join(r["engines_indirect"]), r["kind"], r["confirmation"], r["name"],
                r["start"] or "", r.get("end") or "", r["duration_days"] or "", r["rollout_status"],
                join(r["update_types"]), join(sc["surfaces"]), join(sc["verticals"]),
                join(sc.get("languages", "")), join(sc.get("regions", "")), join(sc.get("regions_excluded", [])),
                "" if imp["score"] is None else imp["score"], imp["confidence"], imp["basis"],
                join(imp.get("affected_verticals", [])), r["summary"]["en"], r["summary"]["de"],
                r["primary_source"], len(r["sources"]), f"{inc['provider']}:{inc['id']}" if inc else "",
                r["review"]["status"], r["updated"], imp.get("see_entry") or "",
                r["announced"] or "",
            ])


def write_dist(entries):
    published = [en for en in entries if not en["meta"].get("draft")]
    published.sort(key=lambda en: (sort_day(en), en["id"]), reverse=True)
    rows = [enrich(en) for en in published]
    stamp = max((en["meta"]["updated"] for en in published), default=None)
    DIST.mkdir(exist_ok=True)
    counts = {}
    for name, feed in FEEDS.items():
        selected = [r for r in rows if in_feed(r, feed["rules"])]
        write_feed(DIST if name == "all" else DIST / name, feed, selected, stamp)
        counts[name] = len(selected)
    (DIST / "taxonomy.json").write_text(json.dumps(TAXONOMY, ensure_ascii=False, indent=1) + "\n")
    return published, counts


def main():
    entries, errors = load()
    drafts = [en["id"] for en in entries if isinstance(en, dict) and en.get("meta", {}).get("draft")]
    if errors:
        print(f"{len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print("  - " + err, file=sys.stderr)
        sys.exit(1)
    if "--check" in sys.argv:
        print(f"OK: {len(entries)} entries valid ({len(drafts)} drafts)")
        return
    published, counts = write_dist(entries)
    print(f"OK: {len(published)} entries written to dist/ ({len(drafts)} drafts skipped) — feeds: "
          + ", ".join(f"{k} {v}" for k, v in counts.items()))
    for d in drafts:
        print(f"  draft: {d}")
    missing = [en["id"] for en in published if en["scope"].get("regions") is None]
    if missing:
        print(f"  note: {len(missing)} older entries without scope.regions (backfill pending)")
    today = dt.date.today()
    for en in published:
        start = en.get("start") or ""
        if en.get("rollout_status") == "rolling_out" and len(start) == 10 \
                and (today - dt.date.fromisoformat(start)).days > 90:
            print(f"  note: {en['id']} is rolling_out for more than 90 days (EDITORIAL §3)")


if __name__ == "__main__":
    main()
