"""Set up, run and log Advent of Code 2026 puzzles.

    python loop.py new 3        make days/day03.py and download your input
    python loop.py run 3        print both answers and how long they took
    python loop.py log 3 --minutes 50 --note "flood fill from the edges"
    python loop.py render       rebuild the README table and charts from log.csv
"""

from __future__ import annotations

import argparse
import ast
import csv
import importlib
import math
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

YEAR = 2026
ROOT = Path(__file__).resolve().parent
DAYS = ROOT / "days"
INPUTS = ROOT / "inputs"
LOG = ROOT / "log.csv"
README = ROOT / "README.md"
THEMES = {
    "light": {"ink": "#191919", "muted": "#666666", "bar": "#257de0", "grid": "#e7e7e7", "axis": "#c2c2c2"},
    "dark": {"ink": "#efefef", "muted": "#9c9c9c", "bar": "#338ced", "grid": "#303030", "axis": "#474747"},
}
CHARTS = {theme: ROOT / f"log-{theme}.svg" for theme in THEMES}
FIELDS = ("day", "stars", "minutes", "runtime_ms", "lines", "note")
START, END = "<!-- log:start -->", "<!-- log:end -->"

TEMPLATE = '''"""day {day}"""

# Paste the puzzle's example between the quotes and its answers into ANSWERS.
# If part 2 comes with its own example, add it as EXAMPLE2.
EXAMPLE = """\\
"""
ANSWERS = (None, None)


def part1(text: str) -> int:
    return 0


def part2(text: str) -> int:
    return 0
'''


# --- puzzles -----------------------------------------------------------------


def day_path(day: int) -> Path:
    return DAYS / f"day{day:02d}.py"


def input_path(day: int) -> Path:
    return INPUTS / f"{day:02d}.txt"


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def clean(text: str) -> str:
    """Puzzle text with Unix line endings and no trailing newline."""
    return text.replace("\r\n", "\n").rstrip("\n")


def load(day: int):
    path = day_path(day)
    if not path.exists():
        sys.exit(f"no {rel(path)} yet: run `python loop.py new {day}` first")
    return importlib.import_module(f"days.{path.stem}")


def fetch_input(day: int) -> None:
    path = input_path(day)
    if path.exists():
        print("kept", rel(path))
        return
    session = os.environ.get("AOC_SESSION", "").strip()
    if not session:
        print(f"AOC_SESSION isn't set, so save your input as {rel(path)} yourself")
        return
    request = urllib.request.Request(
        f"https://adventofcode.com/{YEAR}/day/{day}/input",
        headers={"Cookie": f"session={session}", "User-Agent": "github.com/krsngh/loop-log"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = response.read()
    except urllib.error.HTTPError as err:
        sys.exit(f"couldn't download the input: {err.code} {err.reason} "
                 f"(is day {day} out yet, and is AOC_SESSION still current?)")
    except urllib.error.URLError as err:
        sys.exit(f"couldn't download the input: {err.reason}")
    INPUTS.mkdir(exist_ok=True)
    path.write_bytes(data)
    print("wrote", rel(path))


def solve(day: int) -> list[tuple[object, float]]:
    """Run both parts on your input: [(answer, milliseconds), ...]."""
    module = load(day)
    path = input_path(day)
    if not path.exists():
        sys.exit(f"no input at {rel(path)}: run `python loop.py new {day}` with AOC_SESSION set, or save it there")
    text = clean(path.read_text(encoding="utf-8"))
    results = []
    for part in (module.part1, module.part2):
        start = time.perf_counter()
        answer = part(text)
        results.append((answer, (time.perf_counter() - start) * 1000))
    return results


def count_lines(path: Path) -> int:
    """Lines of solution code: no blanks, comments, docstring, EXAMPLE or ANSWERS."""
    source = path.read_text(encoding="utf-8")
    skip: set[int] = set()
    for node in ast.parse(source).body:
        docstring = isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        fixture = any(isinstance(t, ast.Name) and t.id.startswith(("EXAMPLE", "ANSWERS")) for t in targets)
        if docstring or fixture:
            skip.update(range(node.lineno, node.end_lineno + 1))
    return sum(
        1
        for number, line in enumerate(source.splitlines(), 1)
        if number not in skip and line.strip() and not line.strip().startswith("#")
    )


# --- the log -----------------------------------------------------------------


def read_log() -> list[dict]:
    if not LOG.exists():
        return []
    with LOG.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_log(rows: list[dict]) -> None:
    with LOG.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def table(rows: list[dict]) -> str:
    if not rows:
        return "nothing logged yet."
    stars = sum(int(r["stars"]) for r in rows)
    hours = sum(int(r["minutes"]) for r in rows) / 60
    days = f"{len(rows)} day{'s' if len(rows) != 1 else ''}"
    lines = [
        f"{days} · {stars} stars · {hours:.1f} hours",
        "",
        "<picture>",
        '  <source media="(prefers-color-scheme: dark)" srcset="log-dark.svg">',
        '  <img src="log-light.svg" alt="minutes spent on each day" width="640">',
        "</picture>",
        "",
        "| day | stars | minutes | runtime | lines | what cracked it |",
        "|---:|:---|---:|---:|---:|---|",
    ]
    for r in rows:
        note = r["note"].replace("|", "\\|")
        lines.append(
            f"| {r['day']} | {'★' * int(r['stars'])} | {r['minutes']} "
            f"| {float(r['runtime_ms']):,.1f} ms | {r['lines']} | {note} |"
        )
    return "\n".join(lines)


# --- the chart ---------------------------------------------------------------


def num(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def ticks(longest: int) -> list[int]:
    """Clean y-axis ticks from 0 up past the longest day, at most five steps."""
    for step in (5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240, 360, 480):
        if longest <= step * 4:
            break
    return [step * i for i in range(max(1, math.ceil(longest / step)) + 1)]


def column(x: float, top: float, width: float, base: float) -> str:
    """A column with a 4px rounded top and a square foot on the baseline."""
    r = min(4.0, width / 2, base - top)
    return (
        f"M{num(x)},{num(base)} V{num(top + r)} A{num(r)},{num(r)} 0 0 1 {num(x + r)},{num(top)} "
        f"H{num(x + width - r)} A{num(r)},{num(r)} 0 0 1 {num(x + width)},{num(top + r)} V{num(base)} Z"
    )


def chart(rows: list[dict], theme: str = "light") -> str:
    """Columns of minutes per day. One file per GitHub theme, so the README can pick."""
    color = THEMES[theme]
    width, height = 640, 240
    left, right, top, bottom = 44, 8, 48, 28
    plot_w, plot_h = width - left - right, height - top - bottom
    minutes = {int(r["day"]): int(r["minutes"]) for r in rows}
    slots = max([12, *minutes])
    scale = ticks(max(minutes.values(), default=0))
    slot = plot_w / slots
    bar_w = min(24.0, slot * 0.6)

    def y(value: float) -> float:
        return top + plot_h * (1 - value / scale[-1])

    def centre(day: int) -> float:
        return left + slot * (day - 0.5)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="minutes spent on each advent of code {YEAR} day">',
        "<style>",
        "text { font: 12px system-ui, -apple-system, 'Segoe UI', sans-serif; }",
        ".title { font-size: 14px; font-weight: 600; }",
        f".ink {{ fill: {color['ink']}; }}",
        f".muted {{ fill: {color['muted']}; font-variant-numeric: tabular-nums; }}",
        f".bar {{ fill: {color['bar']}; }}",
        f".grid {{ stroke: {color['grid']}; }}",
        f".axis {{ stroke: {color['axis']}; }}",
        "</style>",
        '<text class="title ink" x="0" y="18">minutes per puzzle</text>',
    ]
    for value in scale:
        level = num(y(value))
        kind = "axis" if value == 0 else "grid"
        out.append(f'<line class="{kind}" x1="{left}" x2="{width - right}" y1="{level}" y2="{level}"/>')
        out.append(f'<text class="muted" x="{left - 8}" y="{level}" dy="4" text-anchor="end">{value}</text>')
    for day in range(1, slots + 1):
        out.append(f'<text class="muted" x="{num(centre(day))}" y="{height - 8}" text-anchor="middle">{day}</text>')
    for day, value in sorted(minutes.items()):
        shape = column(centre(day) - bar_w / 2, y(value), bar_w, y(0))
        out.append(f'<path class="bar" d="{shape}"><title>day {day}: {value} min</title></path>')
    if minutes:
        day, value = max(minutes.items(), key=lambda item: (item[1], -item[0]))
        out.append(
            f'<text class="ink" x="{num(centre(day))}" y="{num(y(value) - 6)}" text-anchor="middle">{value} min</text>'
        )
    else:
        out.append(
            f'<text class="muted" x="{num(left + plot_w / 2)}" y="{num(top + plot_h / 2)}" '
            f'text-anchor="middle">nothing logged yet</text>'
        )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def render(check: bool = False) -> None:
    rows = read_log()
    before, rest = README.read_text(encoding="utf-8").split(START, 1)
    _, after = rest.split(END, 1)
    files = {README: f"{before}{START}\n{table(rows)}\n{END}{after}"}
    files.update({path: chart(rows, theme) for theme, path in CHARTS.items()})
    if check:
        stale = [p.name for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
        if stale:
            sys.exit(f"{', '.join(stale)} out of date with log.csv: run `python loop.py render` and commit")
        print("README.md and the charts match log.csv")
        return
    for path, text in files.items():
        path.write_text(text, encoding="utf-8", newline="\n")


# --- command line ------------------------------------------------------------


def day_number(value: str) -> int:
    day = int(value)
    if not 1 <= day <= 25:
        raise argparse.ArgumentTypeError("the day must be from 1 to 25")
    return day


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="loop.py", description=f"set up, run and log advent of code {YEAR}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("new", help="make the day's file and download your input").add_argument("day", type=day_number)
    commands.add_parser("run", help="print both answers and how long they took").add_argument("day", type=day_number)
    log = commands.add_parser("log", help="record a solved day in log.csv")
    log.add_argument("day", type=day_number)
    log.add_argument("--minutes", type=int, required=True, help="time you spent, from reading to your last star")
    log.add_argument("--note", required=True, help="one line on what cracked it")
    log.add_argument("--stars", type=int, choices=(1, 2), default=2)
    commands.add_parser("render", help="rebuild the README table and charts from log.csv").add_argument(
        "--check", action="store_true", help="fail if they're out of date instead of writing them"
    )
    args = parser.parse_args(argv)

    if args.command == "new":
        path = day_path(args.day)
        if path.exists():
            print("kept", rel(path))
        else:
            path.write_text(TEMPLATE.format(day=args.day), encoding="utf-8", newline="\n")
            print("wrote", rel(path))
        fetch_input(args.day)
    elif args.command == "run":
        for part, (answer, ms) in enumerate(solve(args.day), 1):
            print(f"part {part}: {answer}  ({ms:,.1f} ms)")
    elif args.command == "log":
        if args.minutes < 1:
            sys.exit("--minutes must be at least 1")
        results = solve(args.day)
        row = {
            "day": args.day,
            "stars": args.stars,
            "minutes": args.minutes,
            "runtime_ms": round(sum(ms for _, ms in results), 1),
            "lines": count_lines(day_path(args.day)),
            "note": args.note,
        }
        rows = {int(r["day"]): r for r in read_log()}
        rows[args.day] = row
        write_log([rows[d] for d in sorted(rows)])
        render()
        print(f"logged day {args.day}: {args.minutes} min, {row['runtime_ms']:,} ms, {row['lines']} lines")
    else:
        render(check=args.check)


if __name__ == "__main__":
    main()
