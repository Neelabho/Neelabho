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
    lines = ["| Project | Pull request | Status |", "|---|---|---|"]
    lines += [row(p, f"✅ Merged {p['merged_at'][:7]}") for p in merged]
    lines += [row(p, "🕓 Open, in review") for p in open_]
    return "\n".join(lines)


def card(prs: list[dict]) -> str:
    """An SVG summary card: counts plus one chip per project, merged ones filled."""
    bg, ink, soft, amber, ok = "#070605", "#ece6da", "#9a9388", "#e8a33d", "#9fbf7a"
    mono = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    sans = "'Segoe UI', -apple-system, Helvetica, Arial, sans-serif"
    merged = [p for p in prs if p["merged_at"]]
    open_ = [p for p in prs if p["state"] == "open" and not p["merged_at"]]
    projects: dict[str, str] = {}
    for p in merged + open_:
        projects.setdefault(p["repo"].split("/")[1], "merged" if p["merged_at"] else "open")
    w, h = 1200, 210
    stats = [(len(merged), "merged", ok), (len(open_), "in review", amber), (len(projects), "projects", ink)]
    out = []
    for i, (n, label, color) in enumerate(stats):
        x = 60 + i * 190
        out.append(f'<text x="{x}" y="104" font-family="{sans}" font-size="64" font-weight="800" fill="{color}" class="n" style="animation-delay:{i * .2}s">{n}</text>'
                   f'<text x="{x + 2}" y="136" font-family="{mono}" font-size="15" fill="{soft}">{label}</text>')
    x, y = 640, 58
    for name, status in projects.items():
        tw = len(name) * 8.4 + 34
        if x + tw > w - 40:
            x, y = 640, y + 40
        color = ok if status == "merged" else amber
        fill = f'fill="{color}" fill-opacity=".14"' if status == "merged" else 'fill="none"'
        out.append(f'<rect x="{x}" y="{y}" width="{tw:.0f}" height="28" rx="14" {fill} stroke="{color}" stroke-opacity=".6"/>'
                   f'<circle cx="{x + 15}" cy="{y + 14}" r="4" fill="{color}"/>'
                   f'<text x="{x + 25}" y="{y + 19}" font-family="{mono}" font-size="13" fill="{ink}">{name}</text>')
        x += tw + 10
    out.append(f'<text x="60" y="178" font-family="{mono}" font-size="13" fill="{soft}">'
               f'<tspan fill="{ok}">●</tspan> merged   <tspan fill="{amber}">●</tspan> open · updated daily from GitHub</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{len(merged)} merged and {len(open_)} open pull requests across {len(projects)} projects">'
            '<style>.n{animation:up .9s ease-out both}@keyframes up{from{opacity:0;transform:translateY(14px)}}</style>'
            f'<rect width="{w}" height="{h}" rx="22" fill="{bg}"/>'
            f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="22" fill="none" stroke="{amber}" stroke-opacity=".18"/>'
            + "".join(out) + "</svg>\n")


def main() -> None:
    refs = json.loads((ROOT / "prs.json").read_text())
    prs = [fetch(r) for r in refs]
    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets" / "oss.svg").write_text(card(prs))
    table = render(prs)
    readme = ROOT / "README.md"
    text = readme.read_text()
    new = re.sub(f"{re.escape(START)}.*?{re.escape(END)}", f"{START}\n{table}\n{END}", text, flags=re.S)
    if new != text:
        readme.write_text(new)


if __name__ == "__main__":
    main()
