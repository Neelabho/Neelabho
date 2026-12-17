"""Rebuild the "Built." project cards from the repos pinned on the profile.

Pin, unpin or reorder repos on github.com and the cards follow on the next run:
title from the repo name, text from its description, footer from its languages.
Only the owner's own repos become cards; pinned upstream projects (where the
owner contributed) are left to the open-source section.
"""
import re
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

from gh import LOGIN, graphql
from theme import ASSETS, FONT, write

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- built:start -->", "<!-- built:end -->"
RAW = f"https://raw.githubusercontent.com/{LOGIN}/{LOGIN}/main/assets"

# Only casing the repo name can't carry; anything else is title-cased.
TITLES = {"labellens": "LabelLens", "nodal-stock": "NODAL Stock Mover", "indic-quant-tax": "Indic Quantization Tax"}

QUERY = """query($login: String!) { user(login: $login) { pinnedItems(first: 6, types: REPOSITORY) { nodes {
  ... on Repository { name nameWithOwner url description
    languages(first: 3, orderBy: {field: SIZE, direction: DESC}) { nodes { name } } } } } } }"""


def title(name: str) -> str:
    return TITLES.get(name) or " ".join(w.capitalize() for w in re.split(r"[-_]", name))


def card(name: str, blurb: str, stack: str):
    def render(t: dict) -> str:
        w, h = 600, 300
        lines = wrap(blurb, 46)
        if len(lines) > 4:
            lines = lines[:4]
            lines[3] = lines[3].rstrip(" .,:;") + "…"
        body = "".join(
            f'<text x="36" y="{120 + i * 30}" font-size="21" fill="{t["soft"]}">{escape(line)}</text>'
            for i, line in enumerate(lines)
        )
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(name)}: {escape(blurb)}">
<style>text{{font-family:{FONT}}}</style>
<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="20" fill="{t["card"]}"/>
<text x="36" y="70" font-size="32" font-weight="700" letter-spacing="-.5" fill="{t["ink"]}">{escape(name)}</text>
{body}
<text x="36" y="{h - 38}" font-size="18" fill="{t["soft"]}">{escape(stack)}</text>
<text x="{w - 36}" y="{h - 40}" text-anchor="end" font-size="19" font-weight="500" fill="{t["blue"]}">Learn more ›</text>
</svg>
"""
    return render


def main() -> None:
    repos = [r for r in graphql(QUERY, login=LOGIN)["user"]["pinnedItems"]["nodes"]
             if r["nameWithOwner"].lower().startswith(f"{LOGIN.lower()}/")]
    if not repos:
        return
    for old in ASSETS.glob("card-*.svg"):
        old.unlink()
    links = []
    for r in repos:
        slug = r["nameWithOwner"].replace("/", "--").lower()
        name = title(r["name"])
        stack = " · ".join(lang["name"] for lang in r["languages"]["nodes"])
        write(f"card-{slug}", card(name, r["description"] or "", stack))
        links.append(
            f'<a href="{r["url"]}"><picture><source media="(prefers-color-scheme: dark)" srcset="{RAW}/card-{slug}-dark.svg">'
            f'<img src="{RAW}/card-{slug}-light.svg" width="49%" alt="{escape(name)}"></picture></a>'
        )
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = f"{START}\n<p>\n" + "\n".join(links) + f"\n</p>\n{END}"
    new = re.sub(f"{re.escape(START)}.*?{re.escape(END)}", lambda _: block, text, flags=re.DOTALL)
    if new != text:
        readme.write_text(new)


if __name__ == "__main__":
    main()
