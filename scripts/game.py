"""Four in a row on the profile README, visitors against a search bot.

A visitor clicks a column link, which opens an issue titled `four|drop|<col>`.
The workflow runs `game.py play`: every open move issue is applied oldest first,
the bot answers each one with a negamax search, the board SVG and README are
redrawn, and `game.py reply` comments on and closes the issues once the new
board is pushed.

    python scripts/game.py play     # apply open move issues (needs GITHUB_TOKEN)
    python scripts/game.py reply    # comment on and close the issues just played
    python scripts/game.py render   # redraw the board and README from state
    python scripts/game.py selftest # bot plays itself; checks the rules engine
"""
import json
import os
import random
import re
import sys
import time
import urllib.parse
from pathlib import Path
from xml.sax.saxutils import escape

from theme import FONT, write

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "game" / "state.json"
REPLIES = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "four-replies.json"
START, END = "<!-- game:start -->", "<!-- game:end -->"
TITLE = re.compile(r"^four\|drop\|([1-7])$")

ROWS, COLS, BUDGET = 6, 7, 3.0  # seconds of search per bot move
HUMAN, BOT, EMPTY = "H", "B", "."
ORDER = [3, 2, 4, 1, 5, 0, 6]  # centre first: better pruning


def _windows() -> list[tuple[int, ...]]:
    out = []
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (-1, 1)):
                cells = [(r + i * dr, c + i * dc) for i in range(4)]
                if all(0 <= rr < ROWS and 0 <= cc < COLS for rr, cc in cells):
                    out.append(tuple(rr * COLS + cc for rr, cc in cells))
    return out


WINDOWS = _windows()  # 69 lines of four; row 0 is the bottom
BY_CELL = [[w for w in WINDOWS if i in w] for i in range(ROWS * COLS)]


# --- rules -------------------------------------------------------------------

def heights(board: list[str]) -> list[int]:
    return [sum(board[r * COLS + c] != EMPTY for r in range(ROWS)) for c in range(COLS)]


def drop(board: list[str], h: list[int], col: int, who: str) -> int:
    i = h[col] * COLS + col
    board[i] = who
    h[col] += 1
    return i


def undo(board: list[str], h: list[int], col: int) -> None:
    h[col] -= 1
    board[h[col] * COLS + col] = EMPTY


def line_through(board: list[str], i: int) -> tuple[int, ...] | None:
    who = board[i]
    for w in BY_CELL[i]:
        if all(board[j] == who for j in w):
            return w
    return None


# --- bot ---------------------------------------------------------------------
# Bitboards: bit c*7 + r is column c, row r (row 0 at the bottom); each column
# has one spare bit on top so shifted lines never wrap. `pos` holds the stones of
# the player to move, `mask` every stone. Scores are from the side to move.

H1 = ROWS + 1
BOTTOM = sum(1 << (c * H1) for c in range(COLS))
FULL = BOTTOM * ((1 << ROWS) - 1)
COLUMN = [((1 << ROWS) - 1) << (c * H1) for c in range(COLS)]
WIN = 1000  # a win in n plies scores WIN - plies; heuristics stay far below
# How many lines of four pass through each cell: the classic positional table.
_lines = [[sum(1 for w in WINDOWS if r * COLS + c in w) for c in range(COLS)] for r in range(ROWS)]
WEIGHT = {}
for _r in range(ROWS):
    for _c in range(COLS):
        WEIGHT[_lines[_r][_c]] = WEIGHT.get(_lines[_r][_c], 0) | 1 << (_c * H1 + _r)
ODD_ROWS = sum(1 << (c * H1 + r) for c in range(COLS) for r in range(0, ROWS, 2))  # rows 1, 3, 5 counted from 1


class OutOfTime(Exception):
    pass


def threats(pos: int, mask: int) -> int:
    """Empty cells that would complete four for the owner of `pos`."""
    r = (pos << 1) & (pos << 2) & (pos << 3)
    for s in (H1, H1 - 1, H1 + 1):
        p = (pos << s) & (pos << 2 * s)
        r |= p & (pos << 3 * s)
        r |= p & (pos >> s)
        p = (pos >> s) & (pos >> 2 * s)
        r |= p & (pos << s)
        r |= p & (pos >> 3 * s)
    return r & (FULL ^ mask)


def evaluate(pos: int, mask: int, plies: int) -> int:
    opp = pos ^ mask
    score = sum(w * ((pos & m).bit_count() - (opp & m).bit_count()) for w, m in WEIGHT.items())
    mine, theirs = threats(pos, mask), threats(opp, mask)
    # Zugzwang rule of thumb: the first player wants threats on odd rows, the second on even rows.
    me_first = plies % 2 == 0
    good_me = ODD_ROWS if me_first else FULL ^ ODD_ROWS
    good_op = FULL ^ good_me
    score += 12 * (mine & good_me).bit_count() + 4 * (mine & ~good_me).bit_count()
    score -= 12 * (theirs & good_op).bit_count() + 4 * (theirs & ~good_op).bit_count()
    return max(-WIN // 2, min(WIN // 2, score))


class Engine:
    def __init__(self, deadline: float | None = None):
        self.deadline, self.tt, self.nodes = deadline, {}, 0

    def negamax(self, pos: int, mask: int, plies: int, depth: int, alpha: int, beta: int) -> int:
        self.nodes += 1
        if self.deadline and self.nodes & 1023 == 0 and time.perf_counter() > self.deadline:
            raise OutOfTime
        if mask == FULL:
            return 0
        possible = (mask + BOTTOM) & FULL
        if threats(pos, mask) & possible:
            return WIN - plies - 1
        opp_threats = threats(pos ^ mask, mask)
        forced = possible & opp_threats
        if forced:
            if forced & (forced - 1):
                return -(WIN - plies - 2)  # two threats at once: lost
            possible = forced
        safe = possible & ~(opp_threats >> 1)  # never play just below their threat
        if not safe:
            return -(WIN - plies - 2)
        if depth == 0:
            return evaluate(pos, mask, plies)
        key = pos + mask
        hit = self.tt.get(key)
        if hit and hit[0] >= depth:
            _, flag, val = hit
            if flag == 0:
                return val
            if flag > 0:
                alpha = max(alpha, val)
            else:
                beta = min(beta, val)
            if alpha >= beta:
                return val
        a0 = alpha
        moves = [(threats(pos | (safe & COLUMN[c]), mask | (safe & COLUMN[c])).bit_count(), -abs(c - 3), safe & COLUMN[c])
                 for c in range(COLS) if safe & COLUMN[c]]
        moves.sort(reverse=True)
        best = -WIN
        for _, _, mv in moves:
            score = -self.negamax(pos ^ mask, mask | mv, plies + 1, depth - 1, -beta, -alpha)
            best = max(best, score)
            alpha = max(alpha, score)
            if alpha >= beta:
                break
        self.tt[key] = (depth, 0 if a0 < best < beta else (1 if best >= beta else -1), best)
        return best

    def root(self, pos: int, mask: int, plies: int, depth: int) -> list[tuple[int, int]]:
        scored = []
        for c in ORDER:
            mv = (mask + BOTTOM) & COLUMN[c]
            if not mv:
                continue
            if threats(pos, mask) & mv:
                scored.append((WIN - plies - 1, c))
                continue
            scored.append((-self.negamax(pos ^ mask, mask | mv, plies + 1, depth - 1, -WIN, WIN), c))
        return scored


def to_bits(board: list[str], who: str) -> tuple[int, int, int]:
    pos = mask = 0
    for i, x in enumerate(board):
        if x != EMPTY:
            bit = 1 << ((i % COLS) * H1 + i // COLS)
            mask |= bit
            if x == who:
                pos |= bit
    return pos, mask, mask.bit_count()


def bot_move(board: list[str], who: str = BOT, depth: int | None = None, budget: float | None = None) -> int:
    """Fixed depth if given; otherwise search deeper and deeper until the budget runs out."""
    pos, mask, plies = to_bits(board, who)
    if depth:
        scored = Engine().root(pos, mask, plies, depth)
    else:
        eng = Engine(time.perf_counter() + (budget or BUDGET))
        scored, d = Engine().root(pos, mask, plies, 2), 3
        while d <= ROWS * COLS - plies:
            try:
                scored = eng.root(pos, mask, plies, d)
            except OutOfTime:
                break
            if max(s for s, _ in scored) > WIN // 2 or all(s < -WIN // 2 for s, _ in scored):
                break  # decided either way
            d += 1
    top = max(s for s, _ in scored)
    return random.choice([c for s, c in scored if s >= top - 2])


# --- state -------------------------------------------------------------------

def new_state() -> dict:
    return {"board": EMPTY * ROWS * COLS, "moves": [], "over": None, "game": 1,
            "score": {"visitors": 0, "bot": 0, "draws": 0}, "players": {}, "seen": []}


def load() -> dict:
    return json.loads(STATE.read_text()) if STATE.exists() else new_state()


def save(state: dict) -> None:
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1) + "\n")


def play_move(state: dict, col: int, login: str) -> str:
    """Apply a visitor's move and the bot's answer; return the issue reply."""
    if state["over"]:
        state.update(board=EMPTY * ROWS * COLS, moves=[], over=None, game=state["game"] + 1)
    board = list(state["board"])
    h = heights(board)
    if h[col] == ROWS:
        return f"Column {col + 1} is full, so nothing was played. Pick another column on the profile."
    i = drop(board, h, col, HUMAN)
    state["moves"].append({"by": login, "col": col})
    state["players"][login] = state["players"].get(login, 0) + 1
    reply = f"@{login} dropped a disc in column {col + 1}."
    win = line_through(board, i)
    if win:
        state["over"] = {"winner": "visitors", "line": list(win)}
        state["score"]["visitors"] += 1
        reply += " That's four in a row: **you beat the bot!** 🎉 The next move starts a new game."
    else:
        if all(x == ROWS for x in h):
            state["over"] = {"winner": "draw", "line": []}
            state["score"]["draws"] += 1
            reply += " The board is full: it's a draw."
        else:
            t = time.time()
            c = bot_move(board)
            j = drop(board, h, c, BOT)
            state["moves"].append({"by": "bot", "col": c})
            reply += f" The bot thought for {time.time() - t:.1f} s and answered in column {c + 1}."
            win = line_through(board, j)
            if win:
                state["over"] = {"winner": "bot", "line": list(win)}
                state["score"]["bot"] += 1
                reply += " That's four in a row for the bot. The next move starts a new game."
            elif all(x == ROWS for x in h):
                state["over"] = {"winner": "draw", "line": []}
                state["score"]["draws"] += 1
                reply += " The board is full: it's a draw."
    state["board"] = "".join(board)
    return reply


# --- drawing -----------------------------------------------------------------

def board_svg(state: dict):
    board, over = state["board"], state["over"]
    line = set(over["line"]) if over else set()
    last = None
    if state["moves"]:
        hh = heights(list(board))
        last = (hh[state["moves"][-1]["col"]] - 1) * COLS + state["moves"][-1]["col"]

    def render(t: dict) -> str:
        w, h, cell, x0, y0 = 1200, 620, 76, 42, 92
        out = []
        for c in range(COLS):
            out.append(f'<text x="{x0 + c * cell + cell / 2:.0f}" y="{y0 - 22}" text-anchor="middle" font-size="20" font-weight="600" fill="{t["soft"]}">{c + 1}</text>')
        out.append(f'<rect x="{x0 - 10}" y="{y0 - 6}" width="{COLS * cell + 20}" height="{ROWS * cell + 12}" rx="18" fill="{t["line"]}"/>')
        for r in range(ROWS):
            for c in range(COLS):
                i = r * COLS + c
                cx, cy = x0 + c * cell + cell / 2, y0 + (ROWS - 1 - r) * cell + cell / 2
                fill = {HUMAN: t["blue"], BOT: t["ink"], EMPTY: t["card"]}[board[i]]
                op = ' opacity=".35"' if line and board[i] != EMPTY and i not in line else ""
                out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{cell / 2 - 7:.0f}" fill="{fill}"{op}/>')
                if i == last and not line:
                    out.append(f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="9" fill="{t["card"]}"/>')
        px = x0 + COLS * cell + 70
        if over:
            head = {"visitors": "Visitors win!", "bot": "The bot wins.", "draw": "A draw."}[over["winner"]]
            sub = "Drop a disc to start a new game."
        else:
            head = "Your move." if state["moves"] else "New game."
            sub = "Pick a column below the board."
        s = state["score"]
        humans = [m["by"] for m in state["moves"] if m["by"] != "bot"]
        rows = [
            (f'<text x="{px}" y="{y0 + 30}" font-size="44" font-weight="700" letter-spacing="-1" fill="{t["ink"]}">{head}</text>', 0),
            (f'<text x="{px}" y="{y0 + 70}" font-size="20" fill="{t["soft"]}">{sub}</text>', 0),
            (f'<circle cx="{px + 10}" cy="{y0 + 144}" r="10" fill="{t["blue"]}"/><text x="{px + 32}" y="{y0 + 151}" font-size="20" fill="{t["ink"]}">Visitors (you)</text>', 0),
            (f'<circle cx="{px + 10}" cy="{y0 + 182}" r="10" fill="{t["ink"]}"/><text x="{px + 32}" y="{y0 + 189}" font-size="20" fill="{t["ink"]}">Bot · searches ~3 s a move</text>', 0),
        ]
        out += [r for r, _ in rows]
        for k, (n, label) in enumerate([(s["visitors"], "Visitor wins"), (s["bot"], "Bot wins"), (s["draws"], "Draws")]):
            x = px + k * 150
            out.append(f'<text x="{x}" y="{y0 + 300}" font-size="56" font-weight="700" letter-spacing="-2" fill="{t["ink"]}">{n}</text>'
                       f'<text x="{x + 2}" y="{y0 + 330}" font-size="16" fill="{t["soft"]}">{label}</text>')
        if humans:
            names = list(dict.fromkeys(reversed(humans)))[:3]
            out.append(f'<text x="{px}" y="{y0 + 400}" font-size="17" fill="{t["soft"]}">Game {state["game"]} · move {len(state["moves"])} · '
                       f'last players: {escape(", ".join("@" + n for n in names))}</text>')
        else:
            out.append(f'<text x="{px}" y="{y0 + 400}" font-size="17" fill="{t["soft"]}">Game {state["game"]} · nobody has moved yet</text>')
        out.append(f'<text x="{px}" y="{y0 + 430}" font-size="17" fill="{t["soft"]}">Every move is a GitHub issue, answered by an Action.</text>')
        verdict = {"visitors": "visitors won", "bot": "the bot won", "draw": "a draw"}[over["winner"]] if over else "in progress"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
                f'aria-label="Four in a row, game {state["game"]}, {verdict}. Visitors {s["visitors"]}, bot {s["bot"]}, draws {s["draws"]}.">'
                f'<style>text{{font-family:{FONT}}}</style>'
                f'<rect x="6" y="6" width="{w - 12}" height="{h - 12}" rx="20" fill="{t["card"]}"/>' + "".join(out) + "</svg>\n")
    return render


def readme_block(state: dict) -> str:
    repo = os.environ.get("GITHUB_REPOSITORY", "Neelabho/Neelabho")
    raw = f"https://raw.githubusercontent.com/{repo}/main/assets"
    v = f'{state["game"]}-{len(state["moves"])}'
    h = heights(list(state["board"]))
    links = []
    for c in range(COLS):
        if h[c] == ROWS and not state["over"]:
            links.append(f"<b>{c + 1}</b>&nbsp;full")
            continue
        q = urllib.parse.urlencode({
            "title": f"four|drop|{c + 1}",
            "body": f"Press **Create** to drop your disc in column {c + 1}. The bot answers in about a minute; then refresh the profile.",
        }, quote_via=urllib.parse.quote)
        links.append(f'<a href="https://github.com/{repo}/issues/new?{q}"><b>&nbsp;{c + 1}&nbsp;</b></a>')
    return (f"{START}\n"
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="{raw}/game-dark.svg?v={v}">'
            f'<img src="{raw}/game-light.svg?v={v}" width="100%" alt="Four in a row: the current board"></picture>\n\n'
            f'<p align="center">Drop a disc in column &nbsp; {" &nbsp;·&nbsp; ".join(links)}</p>\n'
            f"{END}")


def render(state: dict) -> None:
    write("game", board_svg(state))
    readme = ROOT / "README.md"
    text = readme.read_text()
    new = re.sub(f"{re.escape(START)}.*?{re.escape(END)}", lambda _: readme_block(state), text, flags=re.DOTALL)
    if new != text:
        readme.write_text(new)


# --- commands ----------------------------------------------------------------

def cmd_play() -> None:
    from gh import REPO, get
    state = load()
    issues = get(f"/repos/{REPO}/issues?state=open&sort=created&direction=asc&per_page=100")
    replies = []
    for it in issues:
        if "pull_request" in it or it["number"] in state["seen"]:
            continue
        m = TITLE.match(it["title"].strip())
        if not m:
            continue
        reply = play_move(state, int(m.group(1)) - 1, it["user"]["login"])
        state["seen"] = (state["seen"] + [it["number"]])[-300:]
        replies.append({"number": it["number"], "body": reply})
    save(state)
    render(state)
    REPLIES.write_text(json.dumps(replies))
    print(f"played {len(replies)} move(s)")


def cmd_reply() -> None:
    from gh import REPO, request
    if not REPLIES.exists():
        return
    profile = f"https://github.com/{REPO.split('/')[0]}"
    for r in json.loads(REPLIES.read_text()):
        body = f"{r['body']}\n\n[See the board on the profile]({profile}). Thanks for playing!"
        request("POST", f"/repos/{REPO}/issues/{r['number']}/comments", {"body": body})
        request("PATCH", f"/repos/{REPO}/issues/{r['number']}", {"state": "closed", "state_reason": "completed"})


def cmd_selftest() -> None:
    """Rules and bot check: the bot must never lose to a 2-ply searcher."""
    global BUDGET
    BUDGET = 0.2
    results = {}
    for seed in range(6):
        random.seed(seed)
        state = new_state()
        while not state["over"]:
            play_move(state, bot_move(list(state["board"]), HUMAN, depth=2), "tester")
        assert sum(c != EMPTY for c in state["board"]) == len(state["moves"])
        results[state["over"]["winner"]] = results.get(state["over"]["winner"], 0) + 1
    assert "visitors" not in results, results
    print(f"bot vs a 2-ply player over 6 games: {results}")


if __name__ == "__main__":
    {"play": cmd_play, "reply": cmd_reply, "render": lambda: render(load()), "selftest": cmd_selftest}[sys.argv[1]]()
