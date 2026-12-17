"""Rebuild the open-source card and table from live pull request states.

Merged PRs are listed as merged (newest first), open PRs as in review (in
prs.json order), and PRs closed without merging are left out, so nothing on
the profile overstates the record.
"""
import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from theme import FONT, write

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
        "title": pr["title"].replace("|", "\\|").replace("[", "\\[").replace("]", "\\]"),
        "url": pr["html_url"],
        "merged_at": pr.get("merged_at"),
        "open": pr["state"] == "open" and not pr.get("merged_at"),
    }


def split(prs: list[dict]) -> tuple[list[dict], list[dict]]:
    merged = sorted((p for p in prs if p["merged_at"]), key=lambda p: p["merged_at"], reverse=True)
    return merged, [p for p in prs if p["open"]]


def table(prs: list[dict]) -> str:
    merged, open_ = split(prs)
    rows = ["| Project | Pull request | Status |", "|---|---|---|"]
    for p in merged:
        when = datetime.fromisoformat(p["merged_at"].replace("Z", "+00:00")).strftime("%b %Y")
        rows.append(f"| [{p['repo']}](https://github.com/{p['repo']}) | [{p['title']}]({p['url']}) | Merged {when} |")
    for p in open_:
        rows.append(f"| [{p['repo']}](https://github.com/{p['repo']}) | [{p['title']}]({p['url']}) | In review |")
    return "\n".join(rows)


def card(prs: list[dict]):
    merged, open_ = split(prs)
    projects: dict[str, bool] = {}
    for p in merged + open_:
        projects.setdefault(p["repo"].split("/")[1], bool(p["merged_at"]))

    def render(t: dict) -> str:
        w, h = 1200, 250
        out = []
        for i, (n, label) in enumerate([(len(merged), "Merged"), (len(open_), "In review"), (len(projects), "Projects")]):
            x = 42 + i * 180
            out.append(f'<text x="{x}" y="118" font-size="72" font-weight="700" letter-spacing="-2" fill="{t["ink"]}">{n}</text>'
                       f'<text x="{x + 2}" y="150" font-size="17" fill="{t["soft"]}">{label}</text>')
        x, y = 640, 62
        for name, is_merged in projects.items():
            tw = len(name) * 8.6 + 32
            if x + tw > w - 42:
                x, y = 640, y + 44
            color = t["blue"] if is_merged else t["soft"]
            out.append(f'<rect x="{x}" y="{y}" width="{tw:.0f}" height="32" rx="16" fill="none" stroke="{color}"/>'
                       f'<text x="{x + tw / 2:.0f}" y="{y + 21}" text-anchor="middle" font-size="14" fill="{color}">{escape(name)}</text>')
            x += tw + 10
        out.append(f'<text x="44" y="{h - 40}" font-size="15" fill="{t["soft"]}">'
                   f'<tspan fill="{t["blue"]}">Blue</tspan>: merged. Grey: in review. Updated daily from GitHub.</text>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
                f'aria-label="{len(merged)} merged and {len(open_)} open pull requests across {len(projects)} projects">'
                f'<style>text{{font-family:{FONT}}}</style>'
                f'<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="20" fill="{t["card"]}"/>'
                + "".join(out) + "</svg>\n")
    return render


def main() -> None:
    prs = [fetch(r) for r in json.loads((ROOT / "prs.json").read_text())]
    write("oss", card(prs))
    readme = ROOT / "README.md"
    text = readme.read_text()
    new = re.sub(f"{re.escape(START)}.*?{re.escape(END)}", f"{START}\n{table(prs)}\n{END}", text, flags=re.S)
    if new != text:
        readme.write_text(new)


if __name__ == "__main__":
    main()
