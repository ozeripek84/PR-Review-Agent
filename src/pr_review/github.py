"""Reviews a real pull request on GitHub, and posts the comments after a person has said yes.

pr-review owner/repo 12                       review, show the drafts, ask, post
pr-review owner/repo 12 --save drafts.json    review and stop, nothing is posted
pr-review --post drafts.json                  post drafts that somebody has approved

Everything goes through the `gh` program, so this code never holds a token.
"""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from pr_review.llm import model
from pr_review.review import build


def run(*command: str, cwd: Path | None = None, send: str | None = None) -> str:
    done = subprocess.run(command, cwd=cwd, input=send, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{' '.join(command[:3])} failed: {done.stderr.strip()[:500]}")
    return done.stdout


def fetch(repo: str, number: int, folder: Path) -> dict:
    """Title, description, and the code on disk before and after the change."""
    pr = json.loads(
        run("gh", "pr", "view", str(number), "-R", repo, "--json", "title,body,baseRefName,headRefOid")
    )
    home = folder / "repo"
    run("gh", "repo", "clone", repo, str(home), "--", "--quiet")
    run("git", "fetch", "--quiet", "origin", f"pull/{number}/head", cwd=home)
    start = run("git", "merge-base", f"origin/{pr['baseRefName']}", pr["headRefOid"], cwd=home).strip()
    for name, commit in (("before", start), ("after", pr["headRefOid"])):
        run("git", "worktree", "add", "--quiet", "--detach", str(folder / name), commit, cwd=home)
    return {
        "title": pr["title"],
        "body": pr["body"] or "",
        "before": str(folder / "before"),
        "after": str(folder / "after"),
        "commit": pr["headRefOid"],
    }


def body(comment: dict) -> str:
    """What stands on GitHub: the problem first, then the test that anyone can run."""
    return (
        f"{comment['problem']}\n\n<details><summary>This test fails on the new code</summary>\n\n"
        f"```python\n{comment['test'].strip()}\n```\n\n</details>"
    )


def payload(commit: str, comments: list[dict]) -> dict:
    """One review with all comments. It never approves and never blocks a pull request."""
    return {
        "commit_id": commit,
        "event": "COMMENT",
        "body": "Automatic review. Every comment below comes with a test that fails.",
        "comments": [
            {"path": c["file"], "line": c["line"], "side": "RIGHT", "body": body(c)} for c in comments
        ],
    }


def post(repo: str, number: int, commit: str, comments: list[dict]) -> None:
    text = json.dumps(payload(commit, comments))
    run("gh", "api", f"repos/{repo}/pulls/{number}/reviews", "--input", "-", send=text)


def show(comments: list[dict]) -> str:
    return "\n\n".join(f"{c['file']}:{c['line']}\n{body(c)}" for c in comments) or "No comments."


def main() -> None:
    args = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    args.add_argument("repo", nargs="?")
    args.add_argument("number", nargs="?", type=int)
    args.add_argument("--save", type=Path)
    args.add_argument("--post", type=Path)
    args = args.parse_args()
    if args.post:
        draft = json.loads(args.post.read_text(encoding="utf-8"))
        if draft["comments"]:
            post(draft["repo"], draft["number"], draft["commit"], draft["comments"])
        print(f"posted {len(draft['comments'])} comments")
        return
    if not (args.repo and args.number):
        raise SystemExit("say which pull request: pr-review owner/repo 12")

    with tempfile.TemporaryDirectory() as folder:
        pr = fetch(args.repo, args.number, Path(folder))
        commit = pr.pop("commit")
        graph = build(
            model(),
            post=lambda comments: post(args.repo, args.number, commit, comments),
            saver=MemorySaver(),
        )
        thread = {"configurable": {"thread_id": "1"}, "recursion_limit": 100}
        state = graph.invoke(pr, thread)
        print(show(state["comments"]))
        if args.save:
            keys = ("file", "line", "problem", "test")
            draft = {"repo": args.repo, "number": args.number, "commit": commit}
            draft["comments"] = [{k: c[k] for k in keys} for c in state["comments"]]
            args.save.write_text(json.dumps(draft, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        elif state["comments"]:
            yes = input("\nPost these comments on GitHub? Type yes: ").strip().lower() == "yes"
            graph.invoke(Command(resume=yes), thread)
            print("posted" if yes else "nothing was posted")


if __name__ == "__main__":
    main()
