"""Build the static SVGs for the profile README (header, project cards, divider).

Palette follows the "After Hours" portfolio: warm night black, paper ink, amber.
Run: python scripts/build_assets.py
"""
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets"
BG, INK, SOFT, FAINT, AMBER, RED, OK = "#070605", "#ece6da", "#9a9388", "#5f5a53", "#e8a33d", "#c4302b", "#9fbf7a"
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

PHRASES = [
    "I build AI tools that run on your own machine.",
    "I fix bugs in open-source ML libraries.",
    "Data Science & AI at BITS Pilani.",
    "Open to remote AI/ML roles.",
]


def header() -> str:
    w, h = 1200, 340
    cycle = 4.0 * len(PHRASES)
    lines, styles = [], []
    for i, p in enumerate(PHRASES):
        start = i / len(PHRASES) * 100
        end = (i + 1) / len(PHRASES) * 100
        width = len(p) * 13.3 + 8
        styles.append(
            f"#p{i}{{animation:show{i} {cycle}s linear infinite}}"
            f"@keyframes show{i}{{0%,{start:.2f}%{{opacity:0}}{start + 0.01:.2f}%,{end - 0.01:.2f}%{{opacity:1}}{end:.2f}%,100%{{opacity:0}}}}"
            f"#c{i}{{animation:type{i} {cycle}s steps({len(p)}) infinite}}"
            f"@keyframes type{i}{{0%,{start:.2f}%{{width:0}}{start + 10:.2f}%,100%{{width:{width:.0f}px}}}}"
        )
        lines.append(
            f'<clipPath id="k{i}"><rect id="c{i}" x="96" y="232" height="36" width="0"/></clipPath>'
            f'<g id="p{i}" opacity="0"><text x="100" y="258" clip-path="url(#k{i})" class="type">{escape(p)}</text></g>'
        )
    bars = "".join(
        f'<rect x="{900 + i * 22}" y="150" width="12" height="80" rx="3" fill="url(#amb)" class="bar" '
        f'style="animation-delay:-{(i * 0.37) % 1.2:.2f}s;transform-origin:{906 + i * 22}px 230px"/>'
        for i in range(10)
    )
    stars = "".join(
        f'<circle cx="{(i * 137) % w}" cy="{(i * 71) % 120 + 14}" r="{1 + i % 2}" fill="{INK}" class="tw" '
        f'style="animation-delay:-{i * 0.53 % 4:.2f}s"/>'
        for i in range(28)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Neelabho Chakraborty, AI/ML engineer">
<defs>
<linearGradient id="amb" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>
<linearGradient id="name" x1="0" x2="1"><stop offset="0" stop-color="{INK}"/><stop offset=".5" stop-color="{AMBER}"/><stop offset="1" stop-color="{INK}"/>
<animate attributeName="x1" values="-1;1" dur="6s" repeatCount="indefinite"/><animate attributeName="x2" values="0;2" dur="6s" repeatCount="indefinite"/></linearGradient>
<radialGradient id="glow" cx=".78" cy=".6" r=".5"><stop offset="0" stop-color="{AMBER}" stop-opacity=".22"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/></radialGradient>
<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="{INK}" stroke-opacity=".05"/></pattern>
{''.join(l.split('<g')[0] for l in lines)}
</defs>
<style>
.type{{font:500 22px {MONO};fill:{INK}}}
.bar{{animation:eq 1.2s ease-in-out infinite}}
@keyframes eq{{0%,100%{{transform:scaleY(.25)}}50%{{transform:scaleY(1)}}}}
.tw{{animation:tw 4s ease-in-out infinite}}
@keyframes tw{{0%,100%{{opacity:.08}}50%{{opacity:.7}}}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
{''.join(styles)}
</style>
<rect width="{w}" height="{h}" rx="22" fill="{BG}"/>
<rect width="{w}" height="{h}" rx="22" fill="url(#grid)"/>
<rect width="{w}" height="{h}" rx="22" fill="url(#glow)"/>
{stars}
<text x="100" y="118" font-family="{MONO}" font-size="18" letter-spacing="4" fill="{AMBER}">// AFTER HOURS</text>
<text x="96" y="190" font-family="{SANS}" font-size="64" font-weight="800" fill="url(#name)">Neelabho Chakraborty</text>
<text x="76" y="258" font-family="{MONO}" font-size="22" fill="{AMBER}">&gt;</text>
{''.join('<g' + l.split('<g', 1)[1] for l in lines)}
{bars}
<rect x="884" y="236" width="230" height="2" fill="{FAINT}"/>
<text x="100" y="306" font-family="{MONO}" font-size="15" fill="{SOFT}">India · remote · neelabho.pages.dev</text>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="22" fill="none" stroke="{INK}" stroke-opacity=".12"/>
</svg>
"""


CARDS = [
    ("nook", "01", "Nook", "Your MacBook's notch, put to work: a file shelf and a private local AI assistant over Ollama. Streaming, cancellation, no telemetry, no dependencies.", ["Swift 6", "SwiftUI", "Ollama", "macOS"], "notch"),
    ("ufii", "02", "Urban Flood Intelligence", "Geospatial ML for urban waterlogging in Kolkata: 12 public datasets, spatial CV ROC-AUC 0.84–0.90, SHAP explanations and an honest list of what the data can't predict.", ["Python", "scikit-learn", "SHAP", "MapLibre"], "map"),
    ("nodal", "03", "NODAL Stock Mover", "Hackathon build for a fashion retailer: a daily, ready-to-approve list of stock moves, each checked by an independent validator and explained in one line.", ["Python", "Rules engine", "Live demo"], "flow"),
    ("gtfs", "04", "Kolkata Bus GTFS", "A phone-friendly collector for recording Kolkata bus routes and stops, building toward an open GTFS transit dataset.", ["HTML", "JavaScript", "Open data"], "route"),
]


def glyph(kind: str) -> str:
    g = f'fill="none" stroke="{AMBER}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "notch":
        return f'<path {g} d="M0 6h22a6 6 0 0 1 6 6v4a6 6 0 0 0 6 6h28a6 6 0 0 0 6-6v-4a6 6 0 0 1 6-6h22"/><circle cx="48" cy="40" r="4" fill="{AMBER}" class="pulse"/>'
    if kind == "map":
        cells = "".join(
            f'<rect x="{x * 16}" y="{y * 12}" width="14" height="10" rx="2" fill="{AMBER}" opacity="{0.15 + ((x * 7 + y * 3) % 6) / 7:.2f}"/>'
            for x in range(6) for y in range(4)
        )
        return cells
    if kind == "flow":
        return (f'<rect {g} x="0" y="14" width="22" height="22" rx="4"/><rect {g} x="70" y="0" width="22" height="18" rx="4"/>'
                f'<rect {g} x="70" y="30" width="22" height="18" rx="4"/><path {g} d="M24 25 C46 25 46 9 66 9M24 25 C46 25 46 39 66 39" class="dash"/>')
    return (f'<path {g} d="M2 40 C20 40 20 8 44 8 S70 40 92 12" class="dash"/>'
            f'<circle cx="2" cy="40" r="5" fill="{AMBER}"/><circle cx="44" cy="8" r="5" fill="{AMBER}"/><circle cx="92" cy="12" r="5" fill="{AMBER}"/>')


def card(slug, num, title, blurb, tags, kind) -> str:
    w, h = 600, 230
    body = "".join(
        f'<text x="32" y="{112 + i * 24}" font-family="{SANS}" font-size="15.5" fill="{SOFT}">{escape(line)}</text>'
        for i, line in enumerate(wrap(blurb, 66)[:4])
    )
    x, chips = 32, []
    for t in tags:
        tw = len(t) * 7.6 + 22
        chips.append(f'<rect x="{x}" y="{h - 46}" width="{tw:.0f}" height="24" rx="12" fill="{AMBER}" fill-opacity=".1" stroke="{AMBER}" stroke-opacity=".45"/>'
                     f'<text x="{x + tw / 2:.0f}" y="{h - 29}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{AMBER}">{escape(t)}</text>')
        x += tw + 8
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title)}">
<style>
.pulse{{animation:p 2s ease-in-out infinite}}@keyframes p{{50%{{opacity:.2}}}}
.dash{{stroke-dasharray:6 6;animation:d 1.5s linear infinite}}@keyframes d{{to{{stroke-dashoffset:-24}}}}
.edge{{animation:e 4s ease-in-out infinite}}@keyframes e{{50%{{stroke-opacity:.55}}}}
</style>
<rect width="{w}" height="{h}" rx="18" fill="{BG}"/>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="18" fill="none" stroke="{AMBER}" stroke-opacity=".18" class="edge"/>
<text x="32" y="46" font-family="{MONO}" font-size="14" fill="{AMBER}">{num}</text>
<text x="32" y="80" font-family="{SANS}" font-size="26" font-weight="700" fill="{INK}">{escape(title)}</text>
<g transform="translate({w - 128} 34)">{glyph(kind)}</g>
{body}
{''.join(chips)}
</svg>
"""


def divider(label: str, slug: str) -> str:
    w = 1200
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 54" width="{w}" height="54" role="img" aria-label="{escape(label)}">
<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{AMBER}" stop-opacity="0"/><stop offset=".5" stop-color="{AMBER}"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/>
<animate attributeName="x1" values="-1;1" dur="5s" repeatCount="indefinite"/><animate attributeName="x2" values="0;2" dur="5s" repeatCount="indefinite"/></linearGradient></defs>
<rect y="26" width="{w}" height="2" fill="url(#g)"/>
<rect x="{w / 2 - len(label) * 7.5 - 28:.0f}" y="9" width="{len(label) * 15 + 56:.0f}" height="36" rx="18" fill="{BG}" stroke="{AMBER}" stroke-opacity=".5"/>
<text x="{w / 2}" y="33" text-anchor="middle" font-family="{MONO}" font-size="16" letter-spacing="3" fill="{AMBER}">{escape(label)}</text>
</svg>
"""


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "header.svg").write_text(header())
    for c in CARDS:
        (OUT / f"card-{c[0]}.svg").write_text(card(*c))
    for slug, label in [("built", "WHAT I'VE BUILT"), ("oss", "OPEN SOURCE"), ("stack", "STACK"), ("activity", "ACTIVITY")]:
        (OUT / f"div-{slug}.svg").write_text(divider(label, slug))


if __name__ == "__main__":
    main()
