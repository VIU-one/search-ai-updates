#!/usr/bin/env python3
"""Decide whether a pull request may be merged automatically.

Runs in the trusted workflow (.github/workflows/auto-merge.yml) with the code from main.
It never executes code from the PR: the changed files are downloaded via the GitHub API
as data and validated with the validator from main.

    python3 scripts/pr_guard.py <pr-number>      # needs GH_TOKEN + GITHUB_REPOSITORY

Exit codes: 0 = auto-merge allowed, 2 = needs maintainer review (labels/comment the PR),
1 = invalid (errors).  Prints a Markdown report to stdout.

Auto-merge policy (see CONTRIBUTING.md):
  * only NEW files under data/entries/YYYY/MM/*.json (edits/deletions -> maintainer review)
  * at most MAX_FILES files per PR
  * every entry passes scripts/build.py validation and has review.status == "community"
  * no meta.draft
  * all source / tracker URLs on domains from schema/source-domains.json (link-spam protection)
  * author account older than MIN_ACCOUNT_AGE_DAYS, not on the blocklist,
    at most MAX_AUTO_MERGES_PER_DAY auto-merged PRs in the last 24 h
  * no duplicate of an existing entry (same status_incident, or same start date + kind + type)
"""
import base64
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402  (validator from main)

ROOT = build.ROOT
MAX_FILES = 10
MIN_ACCOUNT_AGE_DAYS = 90
MAX_AUTO_MERGES_PER_DAY = 3
MAINTAINERS = {"MichaelVIU"}  # GitHub users/orgs whose PRs are never auto-merged by this bot (they merge themselves)
PATH_RE = re.compile(r"^data/entries/\d{4}/\d{2}/[^/]+\.json$")
BLOCKLIST = ROOT / ".github" / "blocked-users.txt"


def gh(*args):
    out = subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout
    return json.loads(out) if out.strip() else None


def allowed_domain(url, domains):
    host = (urlparse(url).hostname or "").lower()
    return urlparse(url).scheme == "https" and any(host == d or host.endswith("." + d) for d in domains)


def main():
    pr_number = int(sys.argv[1])
    repo = os.environ["GITHUB_REPOSITORY"]
    pr = gh(f"repos/{repo}/pulls/{pr_number}")
    author = pr["user"]["login"]
    head_sha = pr["head"]["sha"]
    files = gh(f"repos/{repo}/pulls/{pr_number}/files?per_page=100")

    errors, review = [], []
    domains = [d for group in json.loads((ROOT / "schema" / "source-domains.json").read_text()).values()
               if isinstance(group, list) for d in group]

    # --- author checks -------------------------------------------------------------
    lines = BLOCKLIST.read_text().splitlines() if BLOCKLIST.exists() else []
    blocked = {l.strip() for l in lines if l.strip() and not l.startswith("#")}
    if author in blocked:
        errors.append(f"author @{author} is blocked")
    user = gh(f"users/{author}")
    age = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(user["created_at"].replace("Z", "+00:00"))).days
    if age < MIN_ACCOUNT_AGE_DAYS:
        review.append(f"GitHub account is younger than {MIN_ACCOUNT_AGE_DAYS} days")
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    recent = gh("search/issues", "-X", "GET", "-f",
                f"q=repo:{repo} is:pr is:merged author:{author} label:auto-merged merged:>={since}")
    if recent and recent.get("total_count", 0) >= MAX_AUTO_MERGES_PER_DAY:
        review.append(f"more than {MAX_AUTO_MERGES_PER_DAY} auto-merged PRs in 24 h")
    if author in MAINTAINERS:
        review.append("maintainer PR — merge manually")

    # --- file checks -----------------------------------------------------------------
    if len(files) > MAX_FILES:
        review.append(f"{len(files)} files changed (auto-merge limit {MAX_FILES})")
    existing, _ = build.load()
    by_incident = {(e["status_incident"]["provider"], e["status_incident"]["id"]): e["id"]
                   for e in existing if e.get("status_incident")}
    by_day = {(build.sort_day(e), e["kind"], t): e["id"] for e in existing for t in e["update_types"]}

    for f in files:
        name, status = f["filename"], f["status"]
        if not PATH_RE.match(name):
            review.append(f"`{name}` is outside data/entries/ — only maintainers change code, schema or docs")
            continue
        if status != "added":
            review.append(f"`{name}` is {status} — changes to existing entries are reviewed by a maintainer")
            if status == "removed":
                continue
        blob = gh(f"repos/{repo}/contents/{name}?ref={head_sha}")
        try:
            entry = json.loads(base64.b64decode(blob["content"]))
        except (ValueError, KeyError) as ex:
            errors.append(f"`{name}`: invalid JSON ({ex})")
            continue
        errors += [err.replace(str(ROOT) + "/", "") for err in build.validate(entry, ROOT / name)]
        if not isinstance(entry, dict) or "id" not in entry:
            continue
        if status == "added":
            if entry.get("review", {}).get("status") != "community":
                errors.append(f"`{name}`: community entries must use review.status \"community\"")
            if entry.get("meta", {}).get("draft"):
                errors.append(f"`{name}`: remove meta.draft")
            if entry["id"] in {e["id"] for e in existing}:
                errors.append(f"`{name}`: id already exists")
            inc = entry.get("status_incident") or {}
            key = (inc.get("provider"), inc.get("id"))
            if key in by_incident:
                review.append(f"`{name}`: status incident already covered by `{by_incident[key]}`")
            for t in entry.get("update_types", []):
                dup = by_day.get((build.sort_day(entry), entry.get("kind"), t))
                if dup:
                    review.append(f"`{name}`: possible duplicate of `{dup}`")
        urls = [s.get("url", "") for s in entry.get("sources", [])]
        urls += [s.get("archive_url") for s in entry.get("sources", []) if s.get("archive_url")]
        urls += [r.get("source_url", "") for r in entry.get("impact", {}).get("tracker_readings", [])]
        for u in urls:
            if not allowed_domain(u, domains):
                review.append(f"`{name}`: link to non-allowlisted domain {urlparse(u).hostname or u}")

    # --- report ----------------------------------------------------------------------
    print(f"### Automatic check for PR #{pr_number}\n")
    if errors:
        print("**❌ Validation failed** — please fix:\n")
        print("\n".join(f"- {e}" for e in errors))
        return 1
    if review:
        print("**⏸ Valid, but needs a maintainer review** (no auto-merge):\n")
        print("\n".join(f"- {r}" for r in dict.fromkeys(review)))
        return 2
    print("**✅ All checks passed — merging automatically.** Entries are shown as \"community, not yet verified\" until a maintainer reviews them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
