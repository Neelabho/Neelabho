"""Rebuild the open-source card and table from GitHub itself.

Every pull request the profile owner opened on someone else's repository is
found with the search API, so a new PR shows up without anyone editing a list.
Merged PRs are listed as merged (newest first), open PRs as in review (newest
first), and PRs closed without merging are left out, so nothing on the profile
overstates the record.
"""
import re
import urllib.parse
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from gh import LOGIN, get
from theme import FONT, write

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- prs:start -->", "<!-- prs:end -->"


def fetch() -> list[dict]:
    q = urllib.parse.quote(f"type:pr author:{LOGIN} -user:{LOGIN}")
    prs, page = [], 1
    while True:
        res = get(f"/search/issues?q={q}&sort=created&order=desc&per_page=100&page={page}")
        for it in res["items"]:
            merged_at = (it.get("pull_request") or {}).get("merged_at")
            if it["state"] != "open" and not merged_at:
                continue  # closed without merging
            prs.append({
                "repo": it["repository_url"].split("/repos/", 1)[1],
                "title": it["title"].replace("|", "\\|").replace("[", "\\[").replace("]", "\\]"),
                "url": it["html_url"],
                "merged_at": merged_at,
                "created_at": it["created_at"],
            })
        if len(res["items"]) < 100 or page * 100 >= res["total_count"]:
            return prs
        page += 1


def split(prs: list[dict]) -> tuple[list[dict], list[dict]]:
    merged = sorted((p for p in prs if p["merged_at"]), key=lambda p: p["merged_at"], reverse=True)
    open_ = sorted((p for p in prs if not p["merged_at"]), key=lambda p: p["created_at"], reverse=True)
    return merged, open_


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
        w = 1200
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
        h = max(250, y + 32 + 90)
        out.append(f'<text x="44" y="{h - 40}" font-size="15" fill="{t["soft"]}">'
                   f'<tspan fill="{t["blue"]}">Blue</tspan>: has a merged PR. Grey: in review. Updated from GitHub every 6 hours.</text>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
                f'aria-label="{len(merged)} merged and {len(open_)} open pull requests across {len(projects)} projects">'
                f'<style>text{{font-family:{FONT}}}</style>'
                f'<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="20" fill="{t["card"]}"/>'
                + "".join(out) + "</svg>\n")
    return render


def main() -> None:
    prs = fetch()
    write("oss", card(prs))
    readme = ROOT / "README.md"
    text = readme.read_text()
    new = re.sub(f"{re.escape(START)}.*?{re.escape(END)}", lambda _: f"{START}\n{table(prs)}\n{END}", text, flags=re.DOTALL)
    if new != text:
        readme.write_text(new)


if __name__ == "__main__":
    main()
