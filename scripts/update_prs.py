"""Rewrite the open-source table in README.md from live pull request states.

Merged PRs are listed (newest first) as merged, open PRs as in review (in prs.json order), and PRs closed
without merging are left out, so the table never overstates anything.
"""
import json
import os
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- prs:start -->", "<!-- prs:end -->"


def fetch(ref: str) -> dict:
    repo, number = ref.split("#")
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/pulls/{number}",
        headers={"Accept": "application/vnd.github+json"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        pr = json.load(resp)
    return {
        "repo": repo,
        "number": int(number),
        "title": pr["title"].replace("|", "\\|").replace("[", "\\[").replace("]", "\\]"),
        "url": pr["html_url"],
        "merged_at": pr.get("merged_at"),
        "state": pr["state"],
        "created_at": pr["created_at"],
    }


def row(pr: dict, status: str) -> str:
    return f"| [{pr['repo']}](https://github.com/{pr['repo']}) | [{pr['title']}]({pr['url']}) | {status} |"


def render(prs: list[dict]) -> str:
    merged = sorted((p for p in prs if p["merged_at"]), key=lambda p: p["merged_at"], reverse=True)
    open_ = [p for p in prs if p["state"] == "open" and not p["merged_at"]]  # keep prs.json order
    lines = [f"**{len(merged)} merged · {len(open_)} in review**", "", "| Project | Pull request | Status |", "|---|---|---|"]
    lines += [row(p, f"✅ Merged {p['merged_at'][:7]}") for p in merged]
    lines += [row(p, "🕓 Open, in review") for p in open_]
    return "\n".join(lines)


def main() -> None:
    refs = json.loads((ROOT / "prs.json").read_text())
    table = render([fetch(r) for r in refs])
    readme = ROOT / "README.md"
    text = readme.read_text()
    new = re.sub(f"{re.escape(START)}.*?{re.escape(END)}", f"{START}\n{table}\n{END}", text, flags=re.S)
    if new != text:
        readme.write_text(new)


if __name__ == "__main__":
    main()
