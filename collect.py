"""Write a minimal snapshot of Kiko0301's public merged PRs. Python 3.9+ and gh."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from collections import defaultdict

LOGIN = "Kiko0301"
USER_ID = 191240073
ZONE = dt.timezone(dt.timedelta(hours=8))
UTC = dt.timezone.utc
QUERY = f"author:{LOGIN} is:public is:pr is:merged"
REPO = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")
FIELDS = """{total:.total_count,incomplete:.incomplete_results,
items:[.items[]|{id:.id,number:.number,title:.title,author:.user.id,
repo:.repository_url,merged:.pull_request.merged_at}]}"""


class SnapshotError(Exception):
    pass


def page(query, index):
    command = ["gh", "api", "--hostname", "github.com", "-X", "GET", "search/issues",
               "-f", "q="+query, "-f", "per_page=100", "-f", f"page={index}",
               "-f", "sort=created", "-f", "order=asc", "--jq", FIELDS]
    result = subprocess.run(command, capture_output=True, timeout=65)
    if result.returncode:
        raise SnapshotError(f"GitHub search failed on page {index}. Check gh auth and rate limits.")
    data = json.loads(result.stdout)
    if data.get("incomplete") is not False or type(data.get("total")) is not int:
        raise SnapshotError("GitHub returned incomplete search results")
    return data


def collect(first=dt.date(2008, 1, 1), last=None, bounded=False):
    """Use disjoint UTC merge dates when a search would exceed GitHub's 1,000-result limit."""
    last = last or dt.datetime.now(UTC).date()
    query = QUERY + (f" merged:{first}..{last}" if bounded else "")
    initial = page(query, 1)
    count = initial["total"]
    if count > 1000:
        if last <= first:
            raise SnapshotError("More than 1,000 results in one day")
        mid = first + (last-first)//2
        rows = collect(first, mid, True) + collect(mid+dt.timedelta(days=1), last, True)
    else:
        rows = initial["items"]
        for number in range(2, (count+99)//100 + 1):
            result = page(query, number)
            if result["total"] != count:
                raise SnapshotError("Search changed during pagination")
            rows.extend(result["items"])
    if len(rows) != count or len({row["id"] for row in rows}) != count:
        raise SnapshotError("Missing or duplicate pull requests")
    return rows


def summarize(rows, now):
    groups = defaultdict(list)
    today = now.astimezone(ZONE).date()
    start = today-dt.timedelta(days=29)
    recent = 0
    seen = set()
    for row in rows:
        if row["author"] != USER_ID or not row["merged"]:
            raise SnapshotError("Unexpected PR author or merge state")
        name = row["repo"].removeprefix("https://api.github.com/repos/")
        number = row["number"]
        when = dt.datetime.fromisoformat(row["merged"].replace("Z", "+00:00"))
        key = (name.lower(),number)
        if (not REPO.fullmatch(name) or type(number) is not int or number <= 0
                or not row["title"] or not when.tzinfo or when > now+dt.timedelta(minutes=5)
                or key in seen):
            raise SnapshotError("Invalid PR metadata")
        seen.add(key)
        recent += int(start <= when.astimezone(ZONE).date() <= today)
        groups[name].append({"number": number, "title": " ".join(row["title"].split())[:240],
                             "merged_at": when.astimezone(UTC).isoformat(timespec="seconds")})
    repos = []
    for name, prs in groups.items():
        prs.sort(key=lambda p: (p["merged_at"], p["number"]), reverse=True)
        repos.append({"name":name, "count":len(prs), "latest":prs[:5]})
    repos.sort(key=lambda r: (-r["count"], r["name"].casefold()))
    return {"schema_version":1, "login":LOGIN,
            "generated_at":now.astimezone(ZONE).isoformat(timespec="seconds"),
            "window_start":str(start), "total":len(rows), "repo_count":len(repos),
            "last_30_days":recent, "repositories":repos}


def write_snapshot(path, data):
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    if not data["total"] or (previous and data["total"] < previous["total"]):
        raise SnapshotError("Count decreased. Review repository visibility and search completeness.")
    if previous and data["generated_at"] < previous["generated_at"]:
        raise SnapshotError("Refusing to publish an older snapshot")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(f.name, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path(__file__).with_name("contributions.json"))
    args = parser.parse_args()
    for attempt in range(3):
        try:
            rows = collect()
            data = summarize(rows, dt.datetime.now(UTC))
            write_snapshot(args.output, data)
            print(f'{data["generated_at"]} / {data["total"]} merged / {data["repo_count"]} repos / {data["last_30_days"]} in last 30 days')
            return
        except (SnapshotError, subprocess.TimeoutExpired, ValueError, KeyError) as error:
            print(f"Attempt {attempt+1}: {error}",file=sys.stderr)
            if attempt == 2:
                raise SystemExit("Previous snapshot preserved.")
            time.sleep(4 * (attempt+1))


if __name__ == "__main__":
    main()
