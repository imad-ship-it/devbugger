"""Recover opening-event excerpts for the frozen reports. Run from project/."""
import csv
import html
import re
import time
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parent
FIELDS = ["row_id", "filing_status", "filing_reference", "report_title", "body"]


def published_excerpt(original, published):
    """Keep only matching original spans. Never restore text removed before publication."""
    words = list(re.finditer(r"\S+", original))
    matches = SequenceMatcher(None, [w.group() for w in words], published.split(), autojunk=False)
    chunks = []
    for start, _, size in matches.get_matching_blocks():
        if size >= 3 or (size and size == len(words)):
            chunks.append(original[words[start].start():words[start + size - 1].end()])
    return "\n".join(chunks).strip()


def markdown_body(value):
    soup = BeautifulSoup(value, "html.parser")
    for tag in soup.find_all("pre"):
        tag.replace_with("\n```\n" + tag.get_text().strip("\n") + "\n```\n")
    for tag in soup.find_all("br"):
        tag.replace_with("\n")
    for tag in soup.find_all(["p", "li", "blockquote"]):
        tag.append("\n")
    return soup.get_text()


def record(row, title, body, reference, status):
    title = published_excerpt(title, row["report_title"])
    body = published_excerpt(body, row["body"])
    if not (title or body):
        return None
    return dict(row_id=row["row_id"], filing_status=status, filing_reference=reference,
                report_title=title, body=body)


def github(session, rows):
    result = {}
    # Small batches keep the public read-only endpoint's URL below proxy limits.
    for offset in range(0, len(rows), 32):
        batch = rows[offset:offset + 32]
        by_key = {(r["repository"], int(r["issue_number"])): r for r in batch}
        if not all(re.fullmatch(r"[\w.-]+/[\w.-]+", repo) for repo, _ in by_key):
            raise ValueError("Invalid repository name in the frozen dataset")
        keys = ",".join(f"('{repo}',{number})" for repo, number in by_key)
        repos = ",".join(f"'{repo}'" for repo in sorted({repo for repo, _ in by_key}))
        query = (f"SELECT repo_name,number,toUnixTimestamp(created_at) AS opened,title,body "
                 f"FROM github_events WHERE event_type='IssuesEvent' AND action='opened' "
                 f"AND repo_name IN ({repos}) AND (repo_name,number) IN ({keys}) "
                 "ORDER BY created_at FORMAT JSON")
        response = session.get("https://play.clickhouse.com/", params={"user":"play", "query":query}, timeout=90)
        response.raise_for_status()
        for item in response.json()["data"]:
            row = by_key[item["repo_name"], item["number"]]
            created = datetime.fromisoformat(row["reported_at_utc"]).timestamp()
            if abs(item["opened"] - created) > 300 or row["row_id"] in result:
                continue
            hour = datetime.fromtimestamp(item["opened"], timezone.utc)
            reference = f"https://data.gharchive.org/{hour:%Y-%m-%d}-{hour.hour}.json.gz"
            entry = record(row, item["title"], item["body"], reference, "github_opened")
            if entry:
                result[row["row_id"]] = entry
    return result


def stackoverflow(session, rows):
    result = {}
    for offset in range(0, len(rows), 24):
        batch = {int(r["issue_number"]):r for r in rows[offset:offset + 24]}
        ids = ";".join(map(str, batch))
        page = 1
        while True:
            response = session.get(f"https://api.stackexchange.com/2.3/posts/{ids}/revisions",
                                   params={"site":"stackoverflow", "filter":"withbody", "pagesize":100,
                                           "page":page}, timeout=60)
            response.raise_for_status()
            data = response.json()
            for rev in data["items"]:
                if rev.get("revision_number") != 1 or rev.get("post_type") != "question":
                    continue
                row = batch[rev["post_id"]]
                if rev["creation_date"] != datetime.fromisoformat(row["reported_at_utc"]).timestamp():
                    continue
                link = "https://stackoverflow.com/revisions/" + rev["revision_guid"]
                entry = record(row, html.unescape(rev.get("title", "")), markdown_body(rev.get("body", "")),
                               link, "stackoverflow_revision_1")
                if entry:
                    result[row["row_id"]] = entry
            if data.get("backoff"):
                time.sleep(data["backoff"] + 1)
            if not data["has_more"]:
                break
            page += 1
    return result


def main():
    with (ROOT / "devbugger_dataset_800.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=Retry(
            total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])))
        verified = github(session, [r for r in rows if r["source"] == "GitHub"])
        verified.update(stackoverflow(session, [r for r in rows if r["source"] == "Stack Overflow"]))
    destination = ROOT / "devbugger_filings.csv"
    if destination.exists():
        # Opening revisions are immutable. Public mirrors can lose historical coverage.
        with destination.open(encoding="utf-8", newline="") as previous:
            for row in csv.DictReader(previous):
                if row["filing_status"] != "original_unavailable":
                    verified.setdefault(row["row_id"], row)
    with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=ROOT, delete=False) as out:
        writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in sorted(rows, key=lambda r:int(r["row_id"])):
            writer.writerow(verified.get(row["row_id"], {"row_id": row["row_id"],
                                                         "filing_status": "original_unavailable"}))
    Path(out.name).replace(destination)
    print(f"Saved verified opening versions for {sum(r['row_id'] in verified for r in rows)} of {len(rows)} reports.")


if __name__ == "__main__":
    main()
