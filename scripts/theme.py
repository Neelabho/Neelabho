"""Shared look for every SVG in the README: flat, neutral, one blue accent.

Each asset is written twice, `name-light.svg` and `name-dark.svg`, and the README
picks one with <picture> and prefers-color-scheme.
"""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"

THEMES = {
    "light": {"bg": "#ffffff", "card": "#f5f5f7", "ink": "#1d1d1f", "soft": "#6e6e73", "line": "#d2d2d7", "blue": "#0066cc"},
    "dark": {"bg": "#0d1117", "card": "#161b22", "ink": "#f5f5f7", "soft": "#a1a1a6", "line": "#30363d", "blue": "#2997ff"},
}


def write(name: str, render) -> None:
    """render(theme_dict) -> svg string; writes both variants."""
    ASSETS.mkdir(exist_ok=True)
    for mode, t in THEMES.items():
        (ASSETS / f"{name}-{mode}.svg").write_text(render(t))
