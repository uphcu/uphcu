#!/usr/bin/env python3
"""Refresh the TOP 5 recently-updated repos table in README.md.

Fetches public repos for user `uphcu`, drops the profile repo itself
(`uphcu/uphcu`), forks and archived repos, sorts by `updated_at` desc,
and rewrites the block between RECENT_REPOS markers.
Zero dependencies: stdlib only.
"""

import json
import re
import urllib.request
from pathlib import Path

USER = "uphcu"
SELF_REPO = "uphcu"
LIMIT = 5
ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
START = "<!-- RECENT_REPOS:START -->"
END = "<!-- RECENT_REPOS:END -->"


def fetch_repos() -> list[dict]:
    url = f"https://api.github.com/users/{USER}/repos?per_page=100&sort=updated&direction=desc"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "uphcu-profile-updater",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def cell(text: str | None, limit: int | None = None) -> str:
    if not text:
        return "—"
    clean = " ".join(text.split()).replace("|", "\\|")
    if limit and len(clean) > limit:
        clean = clean[:limit].rsplit(" ", 1)[0] + "…"
    return clean


def build_table(repos: list[dict]) -> str:
    picked = [
        r
        for r in repos
        if r["name"].lower() != SELF_REPO.lower() and not r.get("fork") and not r.get("archived")
    ]
    picked.sort(key=lambda r: r.get("updated_at", ""), reverse=True)
    picked = picked[:LIMIT]

    lines = [
        "| # | Repo | What it does | Lang | Last touched |",
        "| --- | --- | --- | --- | --- |",
    ]
    for i, repo in enumerate(picked, 1):
        lines.append(
            "| {n} | [**{name}**]({url}) | {desc} | {lang} | {date} |".format(
                n=i,
                name=repo["name"],
                url=repo["html_url"],
                desc=cell(repo.get("description"), limit=70),
                lang=cell(repo.get("language")),
                date=(repo.get("updated_at") or "")[:10] or "—",
            )
        )
    return "\n".join(lines)


def main() -> None:
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        raise SystemExit(f"markers not found in {README}")
    table = build_table(fetch_repos())
    new_text, count = re.subn(
        re.escape(START) + r".*?" + re.escape(END),
        f"{START}\n{table}\n{END}",
        text,
        flags=re.DOTALL,
    )
    if count != 1:
        raise SystemExit(f"expected 1 marker block, replaced {count}")
    README.write_text(new_text, encoding="utf-8")
    print(table)


if __name__ == "__main__":
    main()
