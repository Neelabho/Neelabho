"""Build the static SVGs for the profile README: header, section titles, project cards.

Flat and minimal: neutral greys, one blue accent, no gradients or shadows.
Run: python scripts/build_assets.py
"""
from textwrap import wrap
from xml.sax.saxutils import escape

from theme import ASSETS, FONT, write

TAGLINES = [
    "I build AI tools that run on your own machine.",
    "I fix bugs in open-source ML libraries.",
    "Open to remote AI/ML roles.",
]

CARDS = [
    ("nook", "Nook", "Your MacBook's notch, put to work: a file shelf and a private local AI assistant over Ollama. No telemetry, no dependencies.", "Swift 6 · SwiftUI · Ollama"),
    ("ufii", "Urban Flood Intelligence", "Geospatial ML for urban waterlogging in Kolkata. 12 public datasets, spatial cross-validation ROC-AUC 0.84–0.90, SHAP explanations.", "Python · scikit-learn · SHAP · MapLibre"),
    ("nodal", "NODAL Stock Mover", "Hackathon build for a fashion retailer: a daily list of stock moves, each checked by an independent validator and explained in one line.", "Python · Live demo"),
    ("gtfs", "Kolkata Bus GTFS", "A phone-friendly collector for Kolkata bus routes and stops, building toward an open GTFS transit dataset.", "HTML · JavaScript · Open data"),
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


def card(title: str, blurb: str, stack: str):
    def render(t: dict) -> str:
        w, h = 600, 300
        body = "".join(
            f'<text x="36" y="{120 + i * 30}" font-size="21" fill="{t["soft"]}">{escape(line)}</text>'
            for i, line in enumerate(wrap(blurb, 46)[:4])
        )
        return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title)}: {escape(blurb)}">
<style>text{{font-family:{FONT}}}</style>
<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="20" fill="{t["card"]}"/>
<text x="36" y="70" font-size="32" font-weight="700" letter-spacing="-.5" fill="{t["ink"]}">{escape(title)}</text>
{body}
<text x="36" y="{h - 38}" font-size="18" fill="{t["soft"]}">{escape(stack)}</text>
<text x="{w - 36}" y="{h - 40}" text-anchor="end" font-size="19" font-weight="500" fill="{t["blue"]}">Learn more ›</text>
</svg>
"""
    return render


def main() -> None:
    for old in ASSETS.glob("*.svg"):
        if old.name.startswith(("oss-",)):
            continue
        old.unlink()
    write("header", header)
    for slug, title in [("built", "Built."), ("oss", "Open source."), ("stack", "Toolkit.")]:
        write(f"title-{slug}", section(title))
    for slug, title, blurb, stack in CARDS:
        write(f"card-{slug}", card(title, blurb, stack))


if __name__ == "__main__":
    main()
