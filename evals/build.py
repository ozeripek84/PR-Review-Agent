"""Puts a pull request of the exam on disk: the code before, the code after, and the diff between them."""

import difflib
import shutil
from pathlib import Path

BASE = Path(__file__).parent / "base"


def _replace(path: Path, edits: list[tuple[str, str]]) -> None:
    text = path.read_text(encoding="utf-8")
    for old, new in edits:
        assert text.count(old) == 1, f"{path.name}: {old[:50]!r} is there {text.count(old)} times"
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def build(pr: dict, buggy: bool, folder: Path) -> dict:
    before, after = folder / "before", folder / "after"
    for side in (before, after):
        shutil.copytree(BASE, side, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    _replace(after / "parcelkit" / pr["file"], pr["edits"])
    for name, edits in pr.get("more", {}).items():
        _replace((after / "parcelkit" / name).resolve(), edits)
    where = None
    if buggy:
        name = pr.get("bug_file", pr["file"])
        path = after / "parcelkit" / name
        good = path.read_text(encoding="utf-8").splitlines()
        _replace(path, [pr["bug"]])
        bad = path.read_text(encoding="utf-8").splitlines()
        if "bug_at" in pr:  # a forgotten caller is not in the diff, so the changed function is the place
            name, text = pr["bug_at"]
            lines = (after / "parcelkit" / name).read_text(encoding="utf-8").splitlines()
            first = last = next(i for i, line in enumerate(lines, 1) if text in line)
        else:
            blocks = [b for b in difflib.SequenceMatcher(None, good, bad).get_opcodes() if b[0] != "equal"]
            first, last = min(b[3] for b in blocks) + 1, max(b[4] for b in blocks)
        where = {"file": f"parcelkit/{name}", "first": first, "last": max(first, last)}
    return {"before": before, "after": after, "diff": diff(before, after), "bug": where}


def diff(before: Path, after: Path) -> str:
    out = []
    for new in sorted(after.rglob("*.py")):
        name = new.relative_to(after)
        old = before / name
        a = old.read_text(encoding="utf-8").splitlines() if old.exists() else []
        b = new.read_text(encoding="utf-8").splitlines()
        if a != b:
            out += difflib.unified_diff(a, b, f"a/{name}", f"b/{name}", lineterm="")
    return "\n".join(out) + "\n"
