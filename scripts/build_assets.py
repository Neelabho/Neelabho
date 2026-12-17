"""Build the static SVGs for the profile README: header and section titles.

Project cards come from pinned repos (update_pins.py), the open-source card from
GitHub search (update_prs.py) and the sorting race from sort_race.py.

Flat and minimal: neutral greys, one blue accent, no gradients or shadows.
Run: python scripts/build_assets.py
"""
from xml.sax.saxutils import escape

from theme import FONT, write

TAGLINES = [
    "I build AI tools that run on your own machine.",
    "I fix bugs in open-source ML libraries.",
    "Open to remote AI/ML roles.",
]


def header(t: dict) -> str:
    w, h, n = 1200, 300, len(TAGLINES)
    cycle = 4 * n
    css, lines = [], []
    for i, line in enumerate(TAGLINES):
        a, b = i / n * 100, (i + 1) / n * 100
        css.append(f"#t{i}{{opacity:0;animation:f{i} {cycle}s ease-in-out infinite}}"
                   f"@keyframes f{i}{{{a:.1f}%{{opacity:0}}{a + 4:.1f}%,{b - 4:.1f}%{{opacity:1}}{b:.1f}%,100%{{opacity:0}}}}")
        lines.append(f'<text id="t{i}" x="0" y="214" font-size="30" font-weight="400" fill="{t["soft"]}">{escape(line)}</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Neelabho Chakraborty. {escape(' '.join(TAGLINES))}">
<style>text{{font-family:{FONT}}}{''.join(css)}</style>
<text x="0" y="78" font-size="20" font-weight="600" fill="{t["blue"]}">AI/ML Engineer</text>
<text x="-4" y="160" font-size="76" font-weight="700" letter-spacing="-2" fill="{t["ink"]}">Neelabho Chakraborty</text>
{''.join(lines)}
<rect x="0" y="{h - 1}" width="{w}" height="1" fill="{t["line"]}"/>
</svg>
"""


def section(title: str):
    def render(t: dict) -> str:
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 90" width="1200" height="90" role="img" aria-label="{escape(title)}">
<text x="0" y="62" font-family="{FONT}" font-size="40" font-weight="700" letter-spacing="-1" fill="{t["ink"]}">{escape(title)}</text>
</svg>
"""
    return render


def main() -> None:
    write("header", header)
    for slug, title in [("built", "Built."), ("oss", "Open source."), ("stack", "Toolkit."), ("race", "Sorting race.")]:
        write(f"title-{slug}", section(title))


if __name__ == "__main__":
    main()
