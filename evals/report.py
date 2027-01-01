"""Fills the tables in README.md from evals/results. With --check it only says whether they are current.

uv run python evals/report.py
"""

import json
import random
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).parent
README = HERE.parent / "README.md"
NAMES = {
    "proof": "**With proof**",
    "no_proof": "The same agent without proof",
    "one_prompt": "One prompt with the whole diff",
}
FIRST = {
    "proof_v1": "With proof, first version",
    "proof": "With proof, as it is now",
    "no_proof": "The same agent without proof",
    "one_prompt": "One prompt with the whole diff",
}
REPEATS = (1, 2, 3)


def load(system: str, seed: int, exam: str = "exam2") -> list[dict] | None:
    path = HERE / "results" / exam / f"{system}__{seed}.json"
    return json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else None


def score(rows: list[dict]) -> dict:
    bugs, clean = [r for r in rows if r["buggy"]], [r for r in rows if not r["buggy"]]
    found, noise = sum(r["found"] for r in bugs), sum(r["noise"] for r in rows)
    useful = sum(len(r["comments"]) for r in rows) - noise
    return {
        "bugs": len(bugs),
        "found": found,
        "quiet": sum(not r["comments"] for r in clean),
        "noise": noise,
        "true": f"{useful / (useful + noise):.0%}" if useful + noise else "no comments",
    }


def interval(values: list[float]) -> tuple[float, float]:
    """95 percent bootstrap interval of a mean. The pull requests are resampled, not the repeats."""
    dice = random.Random(0)
    means = sorted(statistics.fmean(dice.choices(values, k=len(values))) for _ in range(5000))
    return means[125], means[4874]


def main_table() -> str:
    count = score(next(rows for s in NAMES if (rows := load(s, 0))))["bugs"]
    out = [
        f"| Reviewer | Bugs found, of {count} | 95% interval | Silent on a clean twin, of {count} "
        "| Wrong comments | Comments that are true | Seconds |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for system, name in NAMES.items():
        if rows := load(system, 0):
            s, (low, high) = score(rows), interval([float(r["found"]) for r in rows if r["buggy"]])
            out.append(
                f"| {name} | {s['found']} | {low:.0%} to {high:.0%} | {s['quiet']} | {s['noise']} | {s['true']} "
                f"| {statistics.median(r['seconds'] for r in rows):.0f} |"
            )
    return "\n".join(out)


def repeat_table() -> str:
    out = [
        "| Reviewer | Bugs found in each repeat | Silent on a clean twin | Wrong comments |",
        "|---|---:|---:|---:|",
    ]
    for system, name in NAMES.items():
        runs = [load(system, s) for s in REPEATS]
        if all(runs):
            each = [score(r) for r in runs]
            cells = [", ".join(str(s[k]) for s in each) for k in ("found", "quiet", "noise")]
            out.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def first_table() -> str:
    """The exam that showed the faults of the first version."""
    out = [
        "| Reviewer | Bugs found, of 20 | In the repeats | Silent on a clean twin, of 20 | In the repeats "
        "| Wrong comments |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for system, name in FIRST.items():
        s = score(load(system, 0, "exam1"))
        again = [score(rows) for n in REPEATS if (rows := load(system, n, "exam1"))]
        found, quiet = (", ".join(str(a[k]) for a in again) for k in ("found", "quiet"))
        out.append(f"| {name} | {s['found']} | {found} | {s['quiet']} | {quiet} | {s['noise']} |")
    return "\n".join(out)


def tests_line() -> str:
    """Of the tests that came with a comment: how many would also pass on right code?"""
    comments = [c for r in load("proof", 0) if r["buggy"] and r["found"] for c in r["comments"]]
    return f"{sum(c['test_holds'] for c in comments)} of {len(comments)}"


def every_pr() -> str:
    runs = {s: {(r["id"], r["buggy"]): r for r in rows} for s in NAMES if (rows := load(s, 0))}
    some = next(iter(runs.values()))
    out = [f"| Pull request | {' | '.join(NAMES[s] for s in runs)} |", "|---|" + "---|" * len(runs)]
    for (pr, buggy), row in some.items():
        if buggy:
            cells = []
            for rows in runs.values():
                extra = rows[pr, True]["noise"] + rows[pr, False]["noise"]
                cells.append(("found" if rows[pr, True]["found"] else "missed") + (f", {extra} wrong" if extra else ""))
            out.append(f"| {row['title']} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def missed() -> str:
    """Why the bugs that were not found were not found."""
    out = ["| Pull request | What became of the suspicions |", "|---|---|"]
    for r in load("proof", 0):
        if r["buggy"] and not r["found"]:
            why = "; ".join(f"line {d['line']}: {d['why']}" for d in r["dropped"]) or "nothing was suspected"
            out.append(f"| {r['title']} | {why} |")
    return "\n".join(out) if len(out) > 2 else "None."


def main() -> None:
    text = old = README.read_text(encoding="utf-8")
    for name, make in {
        "main": main_table,
        "repeats": repeat_table,
        "prs": every_pr,
        "missed": missed,
        "first": first_table,
        "tests": tests_line,
    }.items():
        text = re.sub(
            rf"(<!-- {name} -->\n).*?(<!-- /{name} -->)", lambda m, f=make: f"{m[1]}{f()}\n{m[2]}", text, flags=re.S
        )
    if "--check" in sys.argv:
        sys.exit("README.md is out of date: run uv run python evals/report.py" if text != old else 0)
    README.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
