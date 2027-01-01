"""Runs one test file against a copy of the code, without secrets and with a time limit.

This is a fence, not a wall: the code runs as your user. Run it on a machine that holds nothing worth
stealing, such as a fresh CI runner. See "Limits" in the README.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pr_review import config


@dataclass(frozen=True)
class Outcome:
    state: str  # passed | failed (an assertion or an error inside the tested code) | broken | timeout
    output: str


def run_test(code: Path, test: str) -> Outcome:
    """failed means that the test ran and was not satisfied; broken means that the test itself is wrong."""
    with tempfile.TemporaryDirectory() as folder:
        place = Path(folder) / "code"
        shutil.copytree(code, place, ignore=shutil.ignore_patterns(".git", "__pycache__", ".venv"))
        (place / "test_proof.py").write_text(test, encoding="utf-8")
        env = {
            "PATH": os.defpath,
            "PYTHONPATH": os.pathsep.join((str(place), str(place / "src"))),
            "PYTHONDONTWRITEBYTECODE": "1",
            "HOME": folder,
        }
        command = [sys.executable, "-m", "pytest", "-q", "-x", "--tb=short", "-p", "no:cacheprovider"]
        try:
            done = subprocess.run(
                [*command, "test_proof.py"],
                cwd=place, env=env, capture_output=True, text=True, timeout=config.TEST_SECONDS,
            )  # fmt: skip
        except subprocess.TimeoutExpired:
            return Outcome("timeout", f"no result after {config.TEST_SECONDS} seconds")
    out = (done.stdout + done.stderr).replace(str(place), "")[-1500:]
    if done.returncode == 0:
        return Outcome("passed", out)
    if done.returncode != 1 or re.search(
        r"(?m)^E +(SyntaxError|ImportError|ModuleNotFoundError|NameError|fixture )", out
    ):
        return Outcome("broken", out)
    return Outcome("failed", out)
