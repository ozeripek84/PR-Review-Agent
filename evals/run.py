"""Shows every pull request of the exam to one reviewer, first the clean twin and then the one with a bug.

uv run python evals/run.py --system proof --set test --seed 0
"""

import argparse
import json
import tempfile
import time
from pathlib import Path

from build import build
from prs import DEV, TEST

from pr_review import config
from pr_review.baselines import one_prompt
from pr_review.llm import model
from pr_review.review import review

RESULTS = Path(__file__).parent / "results"
REPEAT_TEMPERATURE = 0.7  # seed 0 is the real setting, temperature 0; other seeds are repeats with dice
NEAR = 3  # a comment may stand this many lines away from the bug


def hits(comment: dict, bug: dict, words: list[str]) -> bool:
    """A comment has found the bug if it stands there and talks about it."""
    near = bug["first"] - NEAR <= comment["line"] <= bug["last"] + NEAR
    same_file = Path(comment["file"]).name == Path(bug["file"]).name  # some write b/parcelkit/pricing.py
    return same_file and near and any(w in comment["problem"].lower() for w in words)


def answer(system: str, pr: dict, place: dict, llm) -> dict:
    if system == "one_prompt":
        return one_prompt(pr["title"], pr["body"], place["diff"], llm)
    return review(pr["title"], pr["body"], place["before"], place["after"], llm, prove=system == "proof")


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--system", choices=("proof", "no_proof", "one_prompt"), required=True)
    args.add_argument("--set", choices=("dev", "test"), default="dev")
    args.add_argument("--seed", type=int, default=0)
    args.add_argument("--only", nargs="*")
    args = args.parse_args()
    temperature = REPEAT_TEMPERATURE if args.seed else 0
    rows = []
    for pr in DEV if args.set == "dev" else TEST:
        if args.only and pr["id"] not in args.only:
            continue
        for buggy in (False, True):
            started = time.perf_counter()
            with tempfile.TemporaryDirectory() as folder:
                place = build(pr, buggy, Path(folder))
                try:
                    out = answer(args.system, pr, place, model(args.seed, temperature))
                except Exception as error:  # a crash counts as a silent reviewer, and is written down
                    out = {"comments": [], "error": f"{type(error).__name__}: {error}"}
            found = [c for c in out["comments"] if buggy and hits(c, place["bug"], pr["words"])]
            row = {
                "id": pr["id"],
                "title": pr["title"],
                "buggy": buggy,
                "bug": place["bug"],
                "found": bool(found),
                "noise": len(out["comments"]) - len(found),
                "comments": out["comments"],
                "dropped": out.get("dropped", []),
                "error": out.get("error", ""),
                "tokens": out.get("tokens", 0),
                "calls": out.get("calls", 0),
                "seconds": round(time.perf_counter() - started, 1),
            }
            rows.append(row)
            kind, seen = "BUG  " if buggy else "clean", "found" if found else "-    "
            print(
                pr["id"], kind, seen, f"noise {row['noise']}, {row['seconds']}s", row["error"], flush=True
            )
            for c in row["comments"]:
                print("     comment", c["line"], c["problem"][:200], flush=True)
            for d in row["dropped"]:
                print("     dropped", d["line"], d["problem"][:120], "|", d["why"], flush=True)

    bugs, clean = [r for r in rows if r["buggy"]], [r for r in rows if not r["buggy"]]
    print(f"{args.system}: found {sum(r['found'] for r in bugs)} of {len(bugs)}, "
          f"quiet on {sum(not r['comments'] for r in clean)} of {len(clean)} clean ones, "
          f"noise {sum(r['noise'] for r in rows)}")  # fmt: skip
    if args.only:
        return
    folder = RESULTS / args.set
    folder.mkdir(parents=True, exist_ok=True)
    doc = {"system": args.system, "model": config.LLM_MODEL, "seed": args.seed, "temperature": temperature}
    doc["rows"] = rows
    (folder / f"{args.system}__{args.seed}.json").write_text(
        json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
