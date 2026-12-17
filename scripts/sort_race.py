"""A sorting race for the profile README: one animated SVG, no JavaScript.

Insertion sort, merge sort and quicksort get the same shuffled bars and run on
the same clock, one comparison per tick, so the faster algorithm visibly
finishes first. The shuffle is seeded with today's date, and the profile
workflow redraws it, so the race is different every day.

    python scripts/sort_race.py            # today's race
    python scripts/sort_race.py --seed 7   # a fixed race, for checking
"""
import random
import sys
from datetime import date

from theme import FONT, write

N = 40            # bars per panel
TICK = 0.03       # seconds per comparison
HOLD = 3.0        # seconds the finished race stays on screen before it loops
W, H = 1200, 470
PANEL_W, GAP, X0, TOP, BASE = 346, 39, 42, 112, 352


class Recorder:
    """Runs a sort on a list of values and records when each value moves."""

    def __init__(self, values: list[int]):
        self.a = list(values)
        self.ticks = 0
        self.moves: list[tuple[int, dict[int, int]]] = []  # (tick, {value: new index})

    def less(self, x: int, y: int) -> bool:
        self.ticks += 1
        return x < y

    def place(self, changed: dict[int, int]) -> None:
        if self.moves and self.moves[-1][0] == self.ticks:
            self.moves[-1][1].update(changed)  # several moves after one comparison: one slide
        elif changed:
            self.moves.append((self.ticks, changed))

    def swap(self, i: int, j: int) -> None:
        if i != j:
            a = self.a
            a[i], a[j] = a[j], a[i]
            self.place({a[i]: i, a[j]: j})

    def rotate(self, src: int, dst: int) -> None:
        """Move a[src] left to dst, shifting a[dst:src] one place right."""
        if src != dst:
            a = self.a
            a.insert(dst, a.pop(src))
            self.place({a[k]: k for k in range(dst, src + 1)})


def insertion(r: Recorder) -> None:
    for i in range(1, len(r.a)):
        j = i
        while j > 0 and r.less(r.a[j], r.a[j - 1]):
            r.swap(j, j - 1)
            j -= 1


def merge(r: Recorder, lo: int = 0, hi: int | None = None) -> None:
    hi = len(r.a) if hi is None else hi
    if hi - lo < 2:
        return
    mid = (lo + hi) // 2
    merge(r, lo, mid)
    merge(r, mid, hi)
    i, j = lo, mid  # in-place merge: pull the smaller head of the right run into place
    while i < j < hi:
        if r.less(r.a[j], r.a[i]):
            r.rotate(j, i)
            j += 1
        i += 1


def quick(r: Recorder, lo: int = 0, hi: int | None = None) -> None:
    hi = len(r.a) - 1 if hi is None else hi
    if lo >= hi:
        return
    r.swap((lo + hi) // 2, hi)  # middle element as pivot
    pivot, store = r.a[hi], lo
    for k in range(lo, hi):
        if r.less(r.a[k], pivot):
            r.swap(k, store)
            store += 1
    r.swap(store, hi)
    quick(r, lo, store - 1)
    quick(r, store + 1, hi)


RACERS = [("Insertion sort", "O(n²)", insertion), ("Merge sort", "O(n log n)", merge), ("Quicksort", "O(n log n) on average", quick)]


def race(seed: int) -> list[tuple[str, str, Recorder]]:
    values = list(range(1, N + 1))
    random.Random(seed).shuffle(values)
    out = []
    for name, big_o, fn in RACERS:
        r = Recorder(values)
        fn(r)
        assert r.a == sorted(values), name
        out.append((name, big_o, r))
    return out, values


def render(seed: int):
    results, start = race(seed)
    total = (max(r.ticks for _, _, r in results) + 1) * TICK + HOLD
    order = sorted(range(len(results)), key=lambda i: results[i][2].ticks)
    place = {i: rank for rank, i in enumerate(order)}
    step = PANEL_W / N
    bw = step - 2

    def pct(t: float) -> str:
        return f"{min(100.0, t / total * 100):.3f}%"

    def svg(t: dict) -> str:
        css = [f"text{{font-family:{FONT}}}",
               ".b{animation-duration:%.2fs;animation-iteration-count:infinite;animation-timing-function:linear;animation-fill-mode:both}" % total,
               "@media (prefers-reduced-motion:reduce){.b,.done{animation:none!important}}"]
        body = []
        for p, (name, big_o, r) in enumerate(results):
            px = X0 + p * (PANEL_W + GAP)
            body.append(f'<text x="{px}" y="{TOP - 46}" font-size="22" font-weight="700" fill="{t["ink"]}">{name}</text>'
                        f'<text x="{px}" y="{TOP - 20}" font-size="15" fill="{t["soft"]}">{big_o}</text>')
            # keyframes per bar: hold the old slot, then slide to the new one within one tick
            pos = {v: i for i, v in enumerate(start)}
            frames: dict[int, list[str]] = {v: [f"0%{{transform:translateX({pos[v] * step:.1f}px)}}"] for v in start}
            for tick, changed in r.moves:
                t0, t1 = tick * TICK, tick * TICK + TICK * 0.8
                for v, i in changed.items():
                    frames[v].append(f"{pct(t0)}{{transform:translateX({pos[v] * step:.1f}px)}}")
                    frames[v].append(f"{pct(t1)}{{transform:translateX({i * step:.1f}px)}}")
                    pos[v] = i
            for v in start:
                frames[v].append(f"100%{{transform:translateX({pos[v] * step:.1f}px)}}")
                css.append(f"@keyframes p{p}v{v}{{{''.join(frames[v])}}}")
                h = 14 + (BASE - TOP - 24) * v / N
                op = 0.28 + 0.72 * v / N
                body.append(f'<rect class="b" style="animation-name:p{p}v{v};transform:translateX({(v - 1) * step:.1f}px)" '
                            f'x="{px}" y="{BASE - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="2" fill="{t["blue"]}" fill-opacity="{op:.2f}"/>')
            body.append(f'<rect x="{px}" y="{BASE + 6}" width="{PANEL_W - 2}" height="1" fill="{t["line"]}"/>')
            # the result appears when this algorithm finishes
            done = (r.ticks + 1) * TICK
            css.append(f"@keyframes d{p}{{0%,{pct(done)}{{opacity:0}}{pct(done + 0.25)},100%{{opacity:1}}}}")
            medal = ("1st", "2nd", "3rd")[place[p]]
            body.append(f'<text class="done" style="animation:d{p} {total:.2f}s linear infinite both" x="{px}" y="{BASE + 40}" font-size="17" fill="{t["ink"]}">'
                        f'<tspan font-weight="700" fill="{t["blue"]}">{medal}</tspan>  ·  {r.ticks:,} comparisons, {len(r.moves):,} moves</text>')
        body.append(f'<text x="{X0}" y="{H - 22}" font-size="15" fill="{t["soft"]}">The same {N} bars for all three, shuffled fresh every day. '
                    f'One tick is one comparison, so the clock is the work each algorithm does.</text>')
        label = ", ".join(f"{n} {r.ticks} comparisons" for n, _, r in results)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
                f'aria-label="A sorting race on {N} shuffled bars: {label}.">'
                f"<style>{''.join(css)}</style>"
                f'<rect x="6" y="6" width="{W - 12}" height="{H - 12}" rx="20" fill="{t["card"]}"/>'
                + "".join(body) + "</svg>\n")
    return svg, results


def main() -> None:
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else int(date.today().strftime("%Y%m%d"))
    svg, results = render(seed)
    write("race", svg)
    print("  ".join(f"{n}: {r.ticks} comparisons" for n, _, r in results))


if __name__ == "__main__":
    main()
