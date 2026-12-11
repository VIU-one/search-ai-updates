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
    "start", "end", "start_time", "end_time", "date_precision", "rollout_status", "scope",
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
    if not is_date(entry["start"]):
        e("start must be YYYY-MM-DD")
    else:
        if not entry["id"].startswith(entry["start"]):
            e("id must start with the start date")
        y, m = entry["start"][:4], entry["start"][5:7]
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
    for key, vocab in (("surfaces", "surface"), ("verticals", "vertical")):
        vals = scope.get(key) or []
        if not vals:
            e(f"scope.{key} must not be empty")
        for v in vals:
            check_enum(v, vocab, f"scope.{key}")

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
    return entries, errors


def indirect_engines(engines):
    """Engines that are powered by one of the given engines (e.g. bing -> duckduckgo, ecosia …)."""
    return sorted(k for k, v in ENGINES.items() if set(v.get("powered_by", [])) & set(engines) and k not in engines)


def enrich(entry):
    out = dict(entry)
    start = dt.date.fromisoformat(entry["start"])
    end = dt.date.fromisoformat(entry["end"]) if entry.get("end") else None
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
        "types": r["update_types"], "start": r["start"], "end": r.get("end"),
        "start_time": r.get("start_time"), "end_time": r.get("end_time"),
        "impact": r["impact"]["score"], "impact_basis": r["impact"]["basis"], "verticals": r["scope"]["verticals"],
        "surfaces": r["scope"]["surfaces"], "review": r["review"]["status"], "url": r["primary_source"],
    } for r in rows]})

    cols = ["id", "engines", "engines_indirect", "kind", "confirmation", "name", "start", "end", "duration_days",
            "rollout_status", "update_types", "surfaces", "verticals", "languages", "regions", "impact_score",
            "impact_confidence", "impact_basis", "affected_verticals", "summary_en", "summary_de",
            "primary_source", "source_count", "status_incident", "review_status", "updated"]
    join = lambda v: v if isinstance(v, str) else "|".join(v or [])
    with open(directory / "updates.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            sc, imp, inc = r["scope"], r["impact"], r.get("status_incident")
            w.writerow([
                r["id"], join(r["engines"]), join(r["engines_indirect"]), r["kind"], r["confirmation"], r["name"],
                r["start"], r.get("end") or "", r["duration_days"] or "", r["rollout_status"],
                join(r["update_types"]), join(sc["surfaces"]), join(sc["verticals"]),
                join(sc.get("languages", "")), join(sc.get("regions", "")),
                "" if imp["score"] is None else imp["score"], imp["confidence"], imp["basis"],
                join(imp.get("affected_verticals", [])), r["summary"]["en"], r["summary"]["de"],
                r["primary_source"], len(r["sources"]), f"{inc['provider']}:{inc['id']}" if inc else "",
                r["review"]["status"], r["updated"],
            ])


def write_dist(entries):
    published = [en for en in entries if not en["meta"].get("draft")]
    published.sort(key=lambda en: (en["start"], en["id"]), reverse=True)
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


if __name__ == "__main__":
    main()
